# ETL Analytics Pipeline with SQL & Interactive Visualization

**Live Dashboard Link**: [https://nithya-146.github.io/ETL-Analytics-Pipeline/](https://nithya-146.github.io/ETL-Analytics-Pipeline/)

An advanced end-to-end data engineering pipeline that ingests raw transactional CSV data, performs analytical transformations inside a local **DuckDB** instance using advanced SQL (joins, aggregations, window functions), exports the results to **Pandas**, generates interactive **Plotly** charts, compiles a beautiful business report dashboard with **Jinja2**, and schedules updates using **APScheduler**.

---

## Technical Stack & Features
- **Data Ingestion**: Raw CSV datasets (`customers`, `products`, `orders`) loaded automatically into staging tables using DuckDB's blazing fast `read_csv_auto`.
- **SQL Transformations**:
  - Joins to enrich orders with customer segment details and product margins.
  - Aggregations to compute unit velocities, discount values, and net revenue.
  - Window functions (`DENSE_RANK()`, `ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...)`) to score top spenders and category product leaders.
- **Reporting Engine**: Dynamic HTML report using a dark slate glassmorphism theme, built using Jinja2 templates.
- **Data Visualizations**: High-performance Plotly charts (Monthly Revenue trends, Top Customer spend groups, Category share donuts, Product category matrices) customized with transparent backgrounds to blend with the stylesheet.
- **Job Orchestration**: Built-in APScheduler daemon that executes the pipeline continuously on a set interval, updating a system status ledger (`scheduler_log.json`) rendered directly in the dashboard footer.

---

## Directory Structure
```
ETL Analytics Pipeline/
│
├── data/
│   ├── raw/                  # Staging directory for customers, products, and orders CSVs
│   └── processed/            # Location of DuckDB database and scheduler run logs
│
├── report/
│   └── dashboard.html        # Compiled interactive business report (HTML/JS)
│
├── src/
│   ├── generator.py          # Synthetic sales database generator
│   ├── pipeline.py           # Core ETL (DuckDB staging, SQL views, Plotly render, Jinja2 builder)
│   ├── scheduler.py          # Execution scheduler daemon (APScheduler)
│   └── templates/
│       └── report_template.html  # Jinja2 template file (CSS glassmorphism layout)
│
├── requirements.txt          # Python dependencies
├── run.py                    # Root CLI coordinator
└── README.md                 # Project Documentation
```

---

## Setup & Execution

### 1. Install Dependencies
Ensure you have Python 3.10+ installed. Install the required libraries:
```bash
pip install -r requirements.txt
```

### 2. Run a Full Pipeline Cycle (Default)
If you execute the coordinator script with no arguments, it will automatically generate synthetic data, compile the database, run the SQL analytics engine, and produce the dashboard report:
```bash
python run.py
```
After it completes, open the output report at `report/dashboard.html` in your web browser.

### 3. CLI Commands

#### Generate Raw CSV Datasets Only
Creates synthetic customer, product, and order records (5,000 orders over 18 months):
```bash
python run.py --generate
```

#### Execute ETL Pipeline Only
Runs the SQL queries on existing CSVs, regenerates charts, and writes out the HTML report:
```bash
python run.py --etl
```

#### Run the Scheduled Pipeline Daemon
Launches a background scheduling thread that automatically executes the pipeline and refreshes the dashboard at a regular interval.
*Example: Re-run the pipeline and refresh the report dashboard every 30 seconds:*
```bash
python run.py --schedule --interval 30
```
While active, open the dashboard in your browser and check the **System Health & Logs** section to track execution logs, durations, and status codes.

---

## SQL Views & Analytical Definitions

The pipeline sets up 4 core views in `data/processed/analytics.db`:

1. **`v_sales_enriched`**: Joined sales fact table resolving customer details, products, margins, discounts, net revenues, and profits:
   ```sql
   net_revenue = quantity * price * (1 - discount)
   profit = net_revenue - (quantity * cost)
   ```
2. **`v_monthly_revenue`**: Aggregates net sales, order volume, total unit volume, net profit, and profit margins grouped by month label (`YYYY-MM`).
3. **`v_top_customers`**: Aggregates customer totals, ranking spenders globally using a window function:
   ```sql
   DENSE_RANK() OVER (ORDER BY SUM(net_revenue) DESC) AS rank_by_spend
   ```
4. **`v_product_rankings`**: Ranks product metrics partitioned within their parent categories to identify top-performing models:
   ```sql
   ROW_NUMBER() OVER (PARTITION BY product_category ORDER BY net_revenue DESC) AS rank_in_category
   ```
