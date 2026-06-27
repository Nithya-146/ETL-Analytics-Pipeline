import os
import json
import time
import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from src.pipeline import run_etl, LOG_PATH

def log_run(duration, records, status):
    """
    Appends a run entry to the json scheduler execution log.
    """
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    history = []
    
    if os.path.exists(LOG_PATH):
        try:
            with open(LOG_PATH, 'r') as f:
                history = json.load(f)
        except Exception:
            history = []
            
    new_entry = {
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "duration_sec": duration,
        "records_processed": records,
        "status": status
    }
    
    history.append(new_entry)
    # Keep the log history capped at the last 50 runs to manage file size
    history = history[-50:]
    
    try:
        with open(LOG_PATH, 'w') as f:
            json.dump(history, f, indent=2)
    except Exception as e:
        print(f"Error saving scheduler log: {e}")

def scheduled_job():
    """
    Job target that executes the ETL pipeline and records execution results.
    """
    print(f"\n[{datetime.datetime.now()}] --- Executing Scheduled ETL Pipeline ---")
    start_time = time.time()
    status = "Success"
    records_processed = 0
    exec_dur = 0.0
    
    try:
        # Run ETL and grab performance parameters
        exec_dur, records_processed = run_etl()
        print(f"[{datetime.datetime.now()}] ETL Job completed successfully in {exec_dur:.2f}s.")
    except Exception as e:
        status = "Error"
        exec_dur = time.time() - start_time
        print(f"[{datetime.datetime.now()}] ETL Job failed with error: {e}")
        import traceback
        traceback.print_exc()
        
    # Log run summary
    log_run(exec_dur, records_processed, status)

def start_scheduler(interval_seconds=60):
    """
    Starts the BlockingScheduler daemon running at the specified interval.
    """
    scheduler = BlockingScheduler()
    
    # Run the ETL pipeline once immediately on start
    scheduled_job()
    
    # Add interval-based job trigger
    scheduler.add_job(scheduled_job, 'interval', seconds=interval_seconds)
    
    print(f"[{datetime.datetime.now()}] Background daemon active. Running pipeline every {interval_seconds}s.")
    print("Press Ctrl+C to terminate.")
    
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print(f"\n[{datetime.datetime.now()}] Scheduler daemon terminated by user.")

if __name__ == "__main__":
    # Default interval: 60 seconds
    start_scheduler(interval_seconds=60)
