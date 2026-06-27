import argparse
import sys
import os
from src.generator import generate_synthetic_data
from src.pipeline import run_etl
from src.scheduler import start_scheduler

def main():
    parser = argparse.ArgumentParser(description="ETL Analytics Pipeline Coordinator")
    parser.add_argument("-g", "--generate", action="store_true", help="Generate raw customer, product, and order CSV datasets")
    parser.add_argument("-e", "--etl", action="store_true", help="Execute the DuckDB ETL pipeline once to generate report/dashboard.html")
    parser.add_argument("-s", "--schedule", action="store_true", help="Start the scheduler daemon to run the ETL pipeline continuously")
    parser.add_argument("-i", "--interval", type=int, default=60, help="Scheduler execution interval in seconds (default: 60)")
    
    args = parser.parse_args()
    
    # If no flags are provided, run a full sequential run (generate -> ETL) by default
    if not (args.generate or args.etl or args.schedule):
        print("No actions specified. Running a complete generation and ETL cycle by default...")
        print("\nStep 1: Generating synthetic data...")
        generate_synthetic_data()
        print("\nStep 2: Executing ETL Pipeline...")
        run_etl()
        print("\nPipeline run complete. Open 'report/dashboard.html' in your browser to view the report.")
        print("\nAvailable CLI Commands:")
        print("  python run.py --generate       (Only generate data)")
        print("  python run.py --etl            (Only run ETL pipeline once)")
        print("  python run.py --schedule -i 30 (Start scheduler, running every 30s)")
        return

    if args.generate:
        print("Generating synthetic datasets...")
        generate_synthetic_data()

    if args.etl:
        print("\nExecuting ETL Pipeline...")
        try:
            run_etl()
        except FileNotFoundError as e:
            print(f"Error: {e}")
            print("Tip: Run synthetic data generation first: python run.py --generate")
            sys.exit(1)

    if args.schedule:
        print(f"\nStarting ETL Scheduler...")
        # Check if raw data exists, if not generate it first
        if not os.path.exists("data/raw/orders.csv") or not os.path.exists("data/raw/customers.csv"):
            print("Raw data files not detected. Generating default datasets before starting scheduler...")
            generate_synthetic_data()
        start_scheduler(interval_seconds=args.interval)

if __name__ == "__main__":
    main()
