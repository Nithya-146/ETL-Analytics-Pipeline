import os
import json
import datetime
import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from jinja2 import Environment, FileSystemLoader

DB_PATH = 'data/processed/analytics.db'
LOG_PATH = 'data/processed/scheduler_log.json'
TEMPLATE_DIR = 'src/templates'
TEMPLATE_FILE = 'report_template.html'
OUTPUT_REPORT = 'report/dashboard.html'

def get_db_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return duckdb.connect(DB_PATH)

def run_etl(duration_sec=0.0, records_count=0, status="Success", scheduler_active=False):
    """
    Executes the ETL process:
    1. Ingests CSVs into DuckDB
    2. Builds SQL views
    3. Runs analytical calculations
    4. Generates Plotly charts
    5. Reads execution log history
    6. Renders the HTML report
    """
    start_time = datetime.datetime.now()
    
    # 1. Ingestion
    conn = get_db_connection()
    
    # Verify raw files exist, if not print error
    for filename in ['customers.csv', 'products.csv', 'orders.csv']:
        path = f"data/raw/{filename}"
        if not os.path.exists(path):
            raise FileNotFoundError(f"Raw CSV file not found: {path}. Please run data generator first.")

    print(f"[{datetime.datetime.now()}] Ingesting CSV files into DuckDB...")
    conn.execute("CREATE OR REPLACE TABLE raw_customers AS SELECT * FROM read_csv_auto('data/raw/customers.csv');")
    conn.execute("CREATE OR REPLACE TABLE raw_products AS SELECT * FROM read_csv_auto('data/raw/products.csv');")
    conn.execute("CREATE OR REPLACE TABLE raw_orders AS SELECT * FROM read_csv_auto('data/raw/orders.csv');")
    
    # Get total records processed for this run
    orders_count = conn.execute("SELECT COUNT(*) FROM raw_orders").fetchone()[0]

    # 2. Create Analytical Views
    print(f"[{datetime.datetime.now()}] Building SQL transformation views...")
    
    # Enriched sales facts view (joins and calculations)
    conn.execute("""
    CREATE OR REPLACE VIEW v_sales_enriched AS
    SELECT 
        o.order_id,
        CAST(o.order_date AS TIMESTAMP) AS order_date,
        c.customer_id,
        c.name AS customer_name,
        c.segment AS customer_segment,
        c.country AS customer_country,
        p.product_id,
        p.product_name,
        p.category AS product_category,
        o.quantity,
        p.price AS unit_price,
        p.cost AS unit_cost,
        o.discount,
        (o.quantity * p.price) AS gross_revenue,
        (o.quantity * p.price * o.discount) AS discount_amount,
        (o.quantity * p.price * (1 - o.discount)) AS net_revenue,
        (o.quantity * p.cost) AS total_cost,
        (net_revenue - total_cost) AS profit
    FROM raw_orders o
    JOIN raw_customers c ON o.customer_id = c.customer_id
    JOIN raw_products p ON o.product_id = p.product_id;
    """)

    # Monthly revenue & performance metrics view (aggregation)
    conn.execute("""
    CREATE OR REPLACE VIEW v_monthly_revenue AS
    SELECT 
        date_trunc('month', order_date) AS month_date,
        strftime(order_date, '%Y-%m') AS month_label,
        COUNT(DISTINCT order_id) AS total_orders,
        SUM(quantity) AS total_units_sold,
        ROUND(SUM(gross_revenue), 2) AS gross_revenue,
        ROUND(SUM(net_revenue), 2) AS net_revenue,
        ROUND(SUM(profit), 2) AS net_profit,
        ROUND((SUM(profit) / SUM(net_revenue)) * 100, 2) AS profit_margin_pct
    FROM v_sales_enriched
    GROUP BY 1, 2
    ORDER BY month_date ASC;
    """)

    # Top customers view (window ranking)
    conn.execute("""
    CREATE OR REPLACE VIEW v_top_customers AS
    SELECT 
        customer_id,
        customer_name,
        customer_segment,
        customer_country,
        COUNT(DISTINCT order_id) AS total_orders,
        ROUND(SUM(net_revenue), 2) AS total_spend,
        ROUND(SUM(profit), 2) AS total_profit,
        DENSE_RANK() OVER (ORDER BY SUM(net_revenue) DESC) AS rank_by_spend
    FROM v_sales_enriched
    GROUP BY customer_id, customer_name, customer_segment, customer_country;
    """)

    # Product category rankings view (partitioned window ranking)
    conn.execute("""
    CREATE OR REPLACE VIEW v_product_rankings AS
    WITH category_sales AS (
        SELECT 
            product_id,
            product_name,
            product_category,
            SUM(quantity) AS total_units,
            ROUND(SUM(net_revenue), 2) AS net_revenue,
            ROUND(SUM(profit), 2) AS net_profit
        FROM v_sales_enriched
        GROUP BY product_id, product_name, product_category
    )
    SELECT 
        product_id,
        product_name,
        product_category,
        total_units,
        net_revenue,
        net_profit,
        ROW_NUMBER() OVER (PARTITION BY product_category ORDER BY net_revenue DESC) AS rank_in_category
    FROM category_sales;
    """)

    # 3. Fetch KPI Summary Metrics
    print(f"[{datetime.datetime.now()}] Calculating KPIs...")
    kpi_query = """
    SELECT 
        SUM(net_revenue) AS total_rev,
        SUM(profit) AS total_prof,
        COUNT(DISTINCT order_id) AS total_ords,
        COUNT(DISTINCT customer_id) AS total_custs
    FROM v_sales_enriched
    """
    kpis_raw = conn.execute(kpi_query).fetchone()
    
    total_rev = kpis_raw[0] or 0
    total_prof = kpis_raw[1] or 0
    total_ords = kpis_raw[2] or 0
    total_custs = kpis_raw[3] or 0
    
    avg_margin = (total_prof / total_rev) * 100 if total_rev > 0 else 0
    avg_order_val = total_rev / total_ords if total_ords > 0 else 0

    # Top segment by revenue
    top_segment = conn.execute("""
        SELECT customer_segment, SUM(net_revenue) 
        FROM v_sales_enriched 
        GROUP BY 1 ORDER BY 2 DESC LIMIT 1
    """).fetchone()[0]

    kpis = {
        "total_revenue": f"{total_rev:,.2f}",
        "total_profit": f"{total_prof:,.2f}",
        "total_orders": f"{total_ords:,}",
        "active_customers": f"{total_custs:,}",
        "avg_margin": f"{avg_margin:.1f}",
        "avg_order_value": f"{avg_order_val:,.2f}",
        "top_segment": top_segment
    }

    # 4. Export to Pandas and Generate Plotly Charts
    print(f"[{datetime.datetime.now()}] Exporting data to Pandas & generating Plotly charts...")
    
    # Theme configuration matching slate-dark CSS layout
    layout_theme = dict(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Inter, sans-serif", color="#cbd5e1", size=11),
        margin=dict(l=40, r=40, t=40, b=40),
        xaxis=dict(gridcolor='#334155', linecolor='#334155', zeroline=False),
        yaxis=dict(gridcolor='#334155', linecolor='#334155', zeroline=False)
    )
    
    # --- Chart 1: Monthly Revenue & Profit Trend ---
    df_monthly = conn.execute("SELECT month_label, net_revenue, net_profit, profit_margin_pct FROM v_monthly_revenue").fetch_df()
    
    fig_monthly = make_subplots(specs=[[{"secondary_y": True}]])
    # Revenue area chart
    fig_monthly.add_trace(
        go.Scatter(
            x=df_monthly['month_label'], 
            y=df_monthly['net_revenue'],
            name='Net Revenue',
            mode='lines+markers',
            fill='tozeroy',
            line=dict(color='#6366f1', width=3),
            fillcolor='rgba(99, 102, 241, 0.15)'
        ),
        secondary_y=False
    )
    # Profit line chart
    fig_monthly.add_trace(
        go.Scatter(
            x=df_monthly['month_label'], 
            y=df_monthly['net_profit'],
            name='Net Profit',
            mode='lines+markers',
            line=dict(color='#10b981', width=3, dash='dash')
        ),
        secondary_y=False
    )
    # Profit Margin Line
    fig_monthly.add_trace(
        go.Scatter(
            x=df_monthly['month_label'], 
            y=df_monthly['profit_margin_pct'],
            name='Profit Margin %',
            mode='lines',
            line=dict(color='#f59e0b', width=2)
        ),
        secondary_y=True
    )
    
    fig_monthly.update_layout(
        **layout_theme,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified"
    )
    fig_monthly.update_yaxes(title_text="Amount ($)", secondary_y=False, gridcolor='#334155')
    fig_monthly.update_yaxes(title_text="Margin %", secondary_y=True, showgrid=False)
    
    chart_rev_prof_html = fig_monthly.to_html(include_plotlyjs=False, full_html=False, config={'responsive': True})

    # --- Chart 2: Category Revenue Share (Donut) ---
    df_category = conn.execute("SELECT product_category, SUM(net_revenue) as net_revenue FROM v_sales_enriched GROUP BY 1 ORDER BY 2 DESC").fetch_df()
    
    fig_category = px.pie(
        df_category, 
        values='net_revenue', 
        names='product_category',
        hole=0.4,
        color_discrete_sequence=['#6366f1', '#8b5cf6', '#10b981', '#f59e0b', '#ef4444']
    )
    fig_category.update_traces(
        textposition='inside', 
        textinfo='percent+label',
        marker=dict(line=dict(color='#1e293b', width=2))
    )
    fig_category.update_layout(
        **layout_theme,
        showlegend=False
    )
    fig_category.update_layout(
        margin=dict(l=20, r=20, t=20, b=20)
    )
    chart_category_share_html = fig_category.to_html(include_plotlyjs=False, full_html=False, config={'responsive': True})

    # --- Chart 3: Top 10 Customers (Horizontal Bar) ---
    df_customers = conn.execute("SELECT customer_name, total_spend, total_profit FROM v_top_customers ORDER BY total_spend DESC LIMIT 10").fetch_df()
    df_customers = df_customers.sort_values(by='total_spend', ascending=True) # reverse for top-down bar chart
    
    fig_cust = go.Figure()
    fig_cust.add_trace(go.Bar(
        y=df_customers['customer_name'],
        x=df_customers['total_spend'],
        name='Net Spend',
        orientation='h',
        marker=dict(
            color='rgba(139, 92, 246, 0.7)',
            line=dict(color='#8b5cf6', width=1.5)
        )
    ))
    fig_cust.add_trace(go.Bar(
        y=df_customers['customer_name'],
        x=df_customers['total_profit'],
        name='Net Profit Generated',
        orientation='h',
        marker=dict(
            color='rgba(16, 185, 129, 0.7)',
            line=dict(color='#10b981', width=1.5)
        )
    ))
    fig_cust.update_layout(
        **layout_theme,
        barmode='group',
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    chart_top_customers_html = fig_cust.to_html(include_plotlyjs=False, full_html=False, config={'responsive': True})

    # --- Chart 4: Product Category Rankings (Grouped Bar) ---
    # Top product net sales vs profits by category
    df_prod_rank = conn.execute("""
        SELECT product_name, product_category, net_revenue, net_profit
        FROM v_product_rankings 
        WHERE rank_in_category = 1
        ORDER BY net_revenue DESC
    """).fetch_df()
    
    fig_rank = go.Figure()
    fig_rank.add_trace(go.Bar(
        x=df_prod_rank['product_category'],
        y=df_prod_rank['net_revenue'],
        name='Top Product Sales',
        text=df_prod_rank['product_name'],
        textposition='auto',
        marker=dict(
            color='rgba(99, 102, 241, 0.75)',
            line=dict(color='#6366f1', width=1.5)
        )
    ))
    fig_rank.add_trace(go.Bar(
        x=df_prod_rank['product_category'],
        y=df_prod_rank['net_profit'],
        name='Top Product Profit',
        marker=dict(
            color='rgba(16, 185, 129, 0.75)',
            line=dict(color='#10b981', width=1.5)
        )
    ))
    fig_rank.update_layout(
        **layout_theme,
        barmode='group',
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    chart_product_rankings_html = fig_rank.to_html(include_plotlyjs=False, full_html=False, config={'responsive': True})

    # 5. Export Product Rankings Table Data
    # Grab the top 10 products overall
    df_leaderboard = conn.execute("""
        SELECT product_name, product_category, total_units, net_revenue, net_profit, 
               ROW_NUMBER() OVER (ORDER BY net_revenue DESC) as rank_in_category
        FROM (
            SELECT product_name, product_category, SUM(quantity) as total_units, 
                   SUM(net_revenue) as net_revenue, SUM(profit) as net_profit
            FROM v_sales_enriched
            GROUP BY 1, 2
        )
        ORDER BY net_revenue DESC
        LIMIT 8
    """).fetch_df()
    
    top_products = df_leaderboard.to_dict(orient='records')

    # Close DB connection
    conn.close()

    # 6. Read Scheduler Logs
    run_history = []
    if os.path.exists(LOG_PATH):
        try:
            with open(LOG_PATH, 'r') as f:
                run_history = json.load(f)
                # Sort descending by timestamp
                run_history.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
                # Cap at last 10 runs
                run_history = run_history[:10]
        except Exception as e:
            print(f"Error reading scheduler log: {e}")

    # 7. Render Jinja2 Template
    print(f"[{datetime.datetime.now()}] Compiling dashboard report...")
    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
    template = env.get_template(TEMPLATE_FILE)
    
    # Save compilation timestamp
    compilation_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    html_output = template.render(
        last_updated=compilation_time,
        kpis=kpis,
        chart_revenue_profit=chart_rev_prof_html,
        chart_category_share=chart_category_share_html,
        chart_top_customers=chart_top_customers_html,
        chart_product_rankings=chart_product_rankings_html,
        top_products=top_products,
        run_history=run_history
    )
    
    # Write to final locations
    os.makedirs(os.path.dirname(OUTPUT_REPORT), exist_ok=True)
    with open(OUTPUT_REPORT, 'w', encoding='utf-8') as f:
        f.write(html_output)
    
    # Also write to index.html at root for GitHub Pages
    with open('index.html', 'w', encoding='utf-8') as f:
        f.write(html_output)
        
    end_time = datetime.datetime.now()
    exec_dur = (end_time - start_time).total_seconds()
    print(f"[{datetime.datetime.now()}] Report successfully generated at: {OUTPUT_REPORT} (Duration: {exec_dur:.2f}s)")
    
    # If scheduler log reporting is active, return metrics
    return exec_dur, orders_count

if __name__ == "__main__":
    # If run directly, execute manual ETL run
    try:
        run_etl()
    except FileNotFoundError as e:
        print(e)
        print("Tip: Run generator first via: python -m src.generator")
