import pandas as pd
import numpy as np
import mysql.connector
import logging
import os
from sqlalchemy import create_engine

# ── LOGGING ───────────────────────────────────────────────
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.logger import get_logger
log = get_logger(__name__)

# ── CONFIG ────────────────────────────────────────────────
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "",
    "database": "workforce_analytics"
}

OUTPUT_PATH = "../output/reports/"


# ══════════════════════════════════════════════════════════
# DATABASE CONNECTOR
# ══════════════════════════════════════════════════════════


class DBConnector:
    def __init__(self, config):
        self.config = config
        self.engine = create_engine(
            f"mysql+mysqlconnector://{config['user']}:{config['password']}@{config['host']}/{config['database']}"
        )

    def fetch(self, query):
        with self.engine.connect() as conn:
            return pd.read_sql(query, conn)


# ══════════════════════════════════════════════════════════
# ANALYTICS ENGINE
# ══════════════════════════════════════════════════════════
class AnalyticsEngine:
    def __init__(self, db: DBConnector):
        self.db = db

    # ── 1. SALARY ANALYTICS ───────────────────────────────
    def salary_by_department(self):
        log.info("Running: Salary by department...")
        query = """
            SELECT
                d.dept_name,
                COUNT(DISTINCT e.emp_id)        AS total_employees,
                ROUND(AVG(p.basic_salary), 2)   AS avg_salary,
                ROUND(MIN(p.basic_salary), 2)   AS min_salary,
                ROUND(MAX(p.basic_salary), 2)   AS max_salary,
                ROUND(SUM(p.net_salary), 2)     AS total_payroll
            FROM employees e
            JOIN departments d  ON e.dept_id   = d.dept_id
            JOIN payroll p      ON e.emp_id    = p.emp_id
            GROUP BY d.dept_name
            ORDER BY avg_salary DESC
        """
        return self.db.fetch(query)

    # ── 2. ATTRITION ANALYSIS ─────────────────────────────
    def attrition_by_department(self):
        log.info("Running: Attrition analysis...")
        query = """
            SELECT
                d.dept_name,
                COUNT(e.emp_id)                             AS total_employees,
                SUM(CASE WHEN e.status = 'Terminated'
                        THEN 1 ELSE 0 END)                 AS terminated_count,
                ROUND(
                    SUM(CASE WHEN e.status = 'Terminated'
                            THEN 1 ELSE 0 END)
                    / COUNT(e.emp_id) * 100, 2
                )                                           AS attrition_rate_pct
            FROM employees e
            JOIN departments d ON e.dept_id = d.dept_id
            GROUP BY d.dept_name
            ORDER BY attrition_rate_pct DESC
        """
        return self.db.fetch(query)

    # ── 3. MONTHLY PAYROLL TREND ──────────────────────────
    def monthly_payroll_trend(self):
        log.info("Running: Monthly payroll trend...")
        query = """
            SELECT
                DATE_FORMAT(month, '%Y-%m')         AS month,
                ROUND(SUM(net_salary), 2)           AS total_payroll,
                ROUND(AVG(net_salary), 2)           AS avg_net_salary,
                COUNT(*)                            AS employees_paid
            FROM payroll
            WHERE payment_status = 'Paid'
            GROUP BY DATE_FORMAT(month, '%Y-%m')
            ORDER BY month
        """
        return self.db.fetch(query)

    # ── 4. OVERTIME ANALYSIS ──────────────────────────────
    def overtime_by_department(self):
        log.info("Running: Overtime analysis...")
        query = """
            SELECT
                d.dept_name,
                ROUND(AVG(a.overtime_hours), 2)     AS avg_overtime_hrs,
                ROUND(SUM(a.overtime_hours), 2)     AS total_overtime_hrs,
                COUNT(CASE WHEN a.overtime_hours > 2
                           THEN 1 END)              AS high_overtime_days
            FROM attendance a
            JOIN employees e   ON a.emp_id  = e.emp_id
            JOIN departments d ON e.dept_id = d.dept_id
            WHERE a.status = 'Present'
            GROUP BY d.dept_name
            ORDER BY avg_overtime_hrs DESC
        """
        return self.db.fetch(query)

    # ── 5. PERFORMANCE ANALYSIS ───────────────────────────
    def performance_summary(self):
        log.info("Running: Performance summary...")
        query = """
            SELECT
                d.dept_name,
                ROUND(AVG(pf.rating), 2)            AS avg_rating,
                ROUND(AVG(pf.goals_met), 2)         AS avg_goals_met_pct,
                COUNT(CASE WHEN pf.rating >= 4.0
                           THEN 1 END)              AS high_performers,
                COUNT(CASE WHEN pf.rating < 2.5
                           THEN 1 END)              AS low_performers
            FROM performance pf
            JOIN employees e   ON pf.emp_id  = e.emp_id
            JOIN departments d ON e.dept_id  = d.dept_id
            GROUP BY d.dept_name
            ORDER BY avg_rating DESC
        """
        return self.db.fetch(query)

    # ── 6. EXPENSE BREAKDOWN ──────────────────────────────
    def expense_by_department(self):
        log.info("Running: Expense breakdown...")
        query = """
            SELECT
                d.dept_name,
                ex.category,
                ROUND(SUM(ex.amount), 2)            AS total_spent,
                COUNT(*)                            AS num_transactions,
                ROUND(AVG(ex.amount), 2)            AS avg_transaction
            FROM expenses ex
            JOIN departments d ON ex.dept_id = d.dept_id
            GROUP BY d.dept_name, ex.category
            ORDER BY d.dept_name, total_spent DESC
        """
        return self.db.fetch(query)

    # ── 7. TOP & BOTTOM PERFORMERS ────────────────────────
    def top_bottom_performers(self):
        log.info("Running: Top and bottom performers...")
        query = """
            SELECT
                e.emp_code,
                e.full_name,
                d.dept_name,
                e.job_title,
                ROUND(AVG(pf.rating), 2)            AS avg_rating,
                ROUND(AVG(pf.goals_met), 2)         AS avg_goals_met
            FROM performance pf
            JOIN employees e   ON pf.emp_id  = e.emp_id
            JOIN departments d ON e.dept_id  = d.dept_id
            GROUP BY e.emp_id, e.emp_code, e.full_name,
                     d.dept_name, e.job_title
            ORDER BY avg_rating DESC
        """
        df = self.db.fetch(query)
        top5    = df.head(5).copy()
        bottom5 = df.tail(5).copy()
        return top5, bottom5

    # ── 8. ATTENDANCE SUMMARY ─────────────────────────────
    def attendance_summary(self):
        log.info("Running: Attendance summary...")
        query = """
            SELECT
                d.dept_name,
                COUNT(CASE WHEN a.status = 'Present'
                           THEN 1 END)              AS present_days,
                COUNT(CASE WHEN a.status = 'Absent'
                           THEN 1 END)              AS absent_days,
                COUNT(CASE WHEN a.status = 'Leave'
                           THEN 1 END)              AS leave_days,
                ROUND(
                    COUNT(CASE WHEN a.status = 'Present' THEN 1 END)
                    / COUNT(*) * 100, 2
                )                                   AS attendance_rate_pct
            FROM attendance a
            JOIN employees e   ON a.emp_id  = e.emp_id
            JOIN departments d ON e.dept_id = d.dept_id
            GROUP BY d.dept_name
            ORDER BY attendance_rate_pct DESC
        """
        return self.db.fetch(query)


# ══════════════════════════════════════════════════════════
# REPORT EXPORTER
# ══════════════════════════════════════════════════════════
class ReportExporter:
    def __init__(self, output_path):
        self.output_path = output_path
        os.makedirs(output_path, exist_ok=True)

    def to_excel(self, sheets: dict, filename: str):
        """Export multiple DataFrames as sheets in one Excel file."""
        filepath = os.path.join(self.output_path, filename)
        with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
            for sheet_name, df in sheets.items():
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        log.info(f"Report saved: {filepath}")
        return filepath


# ══════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════
def run_analytics():
    log.info("═" * 50)
    log.info("WORKFORCE ANALYTICS — ANALYTICS ENGINE")
    log.info("═" * 50)

    db       = DBConnector(DB_CONFIG)
    engine   = AnalyticsEngine(db)
    exporter = ReportExporter(OUTPUT_PATH)

    # Run all analytics
    salary_df     = engine.salary_by_department()
    attrition_df  = engine.attrition_by_department()
    payroll_df    = engine.monthly_payroll_trend()
    overtime_df   = engine.overtime_by_department()
    perf_df       = engine.performance_summary()
    expense_df    = engine.expense_by_department()
    top5, bottom5 = engine.top_bottom_performers()
    attend_df     = engine.attendance_summary()

    # Print key results to terminal
    print("\n── Salary by Department ──")
    print(salary_df.to_string(index=False))

    print("\n── Attrition Rate ──")
    print(attrition_df.to_string(index=False))

    print("\n── Attendance Rate ──")
    print(attend_df.to_string(index=False))

    print("\n── Top 5 Performers ──")
    print(top5.to_string(index=False))

    print("\n── Bottom 5 Performers ──")
    print(bottom5.to_string(index=False))

    # Export everything to one Excel report
    exporter.to_excel({
        "Salary by Dept":     salary_df,
        "Attrition":          attrition_df,
        "Monthly Payroll":    payroll_df,
        "Overtime":           overtime_df,
        "Performance":        perf_df,
        "Expenses":           expense_df,
        "Top Performers":     top5,
        "Bottom Performers":  bottom5,
        "Attendance":         attend_df,
    }, filename="analytics_report.xlsx")

    log.info("Analytics complete.")


if __name__ == "__main__":
    run_analytics()