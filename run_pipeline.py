"""
run_pipeline.py
═══════════════
Master runner for the Workforce Analytics Platform.
Runs all 4 modules in sequence:
  1. Ingestion   — Excel → MySQL
  2. Analytics   — SQL aggregations → Excel report
  3. Anomaly     — Z-Score + IQR detection → report + charts
  4. Forecasting — Linear trend → 6-month forecast + charts
"""

import sys
import os
import time

# So Python can find the config package from root level
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))

from config.logger import get_logger

log = get_logger("master")


def run_stage(stage_name: str, func):
    log.info("━" * 55)
    log.info(f"STARTING: {stage_name}")
    log.info("━" * 55)
    start = time.time()
    try:
        func()
        elapsed = round(time.time() - start, 2)
        log.info(f"COMPLETED: {stage_name} in {elapsed}s")
    except Exception as e:
        log.error(f"FAILED: {stage_name}")
        log.error(f"  Error: {e}")
        raise


def main():
    log.info("═" * 55)
    log.info("  WORKFORCE ANALYTICS PLATFORM — FULL PIPELINE RUN")
    log.info("═" * 55)

    total_start = time.time()

    from ingestion_pipeline import run_pipeline
    from analytics_engine   import run_analytics
    from anomaly_detector   import run_anomaly_detection
    from forecaster         import run_forecaster

    run_stage("Stage 1 — Data Ingestion",      run_pipeline)
    run_stage("Stage 2 — Analytics Engine",    run_analytics)
    run_stage("Stage 3 — Anomaly Detection",   run_anomaly_detection)
    run_stage("Stage 4 — Payroll Forecasting", run_forecaster)

    total = round(time.time() - total_start, 2)
    log.info("═" * 55)
    log.info(f"  ALL STAGES COMPLETE — Total time: {total}s")
    log.info("  Reports  → output/reports/")
    log.info("  Charts   → output/charts/")
    log.info("  Logs     → output/logs/")
    log.info("═" * 55)


if __name__ == "__main__":
    main()