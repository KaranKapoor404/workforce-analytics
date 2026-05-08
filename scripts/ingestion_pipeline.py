import pandas as pd
import numpy as np
import mysql.connector
from datetime import datetime
import os
import logging

# ── LOGGING SETUP ─────────────────────────────────────────
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.logger import get_logger
log = get_logger(__name__)

# ── CONFIG ────────────────────────────────────────────────
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "",        # default XAMPP password is empty
    "database": "workforce_analytics"
}

BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCEL_PATH = os.path.join(BASE_DIR, "data", "raw", "enterprise_data.xlsx")


# ══════════════════════════════════════════════════════════
# DATABASE HANDLER
# ══════════════════════════════════════════════════════════
class DatabaseHandler:
    def __init__(self, config):
        self.config = config
        self.conn   = None
        self.cursor = None

    def connect(self):
        self.conn   = mysql.connector.connect(**self.config)
        self.cursor = self.conn.cursor()
        log.info("Connected to MySQL database.")

    def disconnect(self):
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        log.info("Database connection closed.")

    def execute(self, query, values=None):
        if values:
            self.cursor.execute(query, values)
        else:
            self.cursor.execute(query)

    def executemany(self, query, values):
        self.cursor.executemany(query, values)
        self.conn.commit()

    def clear_table(self, table):
        self.cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        self.cursor.execute(f"TRUNCATE TABLE {table}")
        self.cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
        self.conn.commit()
        log.info(f"Cleared table: {table}")


# ══════════════════════════════════════════════════════════
# DATA CLEANER
# ══════════════════════════════════════════════════════════
class DataCleaner:

    def clean_departments(self, df):
        log.info("Cleaning departments...")
        df = df.copy()
        df.columns = df.columns.str.strip().str.lower()
        df = df.dropna(subset=["dept_name"])
        df["dept_name"] = df["dept_name"].str.strip().str.title()
        df["budget"]    = pd.to_numeric(df["budget"], errors="coerce").fillna(0)
        log.info(f"  {len(df)} department records ready.")
        return df

    def clean_employees(self, df):
        log.info("Cleaning employees...")
        df = df.copy()
        df.columns = df.columns.str.strip().str.lower()

        # Drop rows missing critical fields
        df = df.dropna(subset=["emp_code", "full_name"])

        # Remove duplicates on emp_code
        before = len(df)
        df = df.drop_duplicates(subset=["emp_code"])
        after = len(df)
        if before != after:
            log.warning(f"  Removed {before - after} duplicate emp_codes.")

        # Clean text fields
        df["full_name"]  = df["full_name"].str.strip().str.title()
        df["email"]      = df["email"].str.strip().str.lower()
        df["job_title"]  = df["job_title"].str.strip()
        df["status"]     = df["status"].str.strip()

        # Validate employment_type
        valid_types = ["Full-Time", "Part-Time", "Contract"]
        df["employment_type"] = df["employment_type"].where(
            df["employment_type"].isin(valid_types), "Full-Time"
        )

        # Clean hire_date
        df["hire_date"] = pd.to_datetime(df["hire_date"], errors="coerce")
        df = df.dropna(subset=["hire_date"])
        df["hire_date"] = df["hire_date"].dt.strftime("%Y-%m-%d")

        log.info(f"  {len(df)} employee records ready.")
        return df

    def clean_payroll(self, df):
        log.info("Cleaning payroll...")
        df = df.copy()
        df.columns = df.columns.str.strip().str.lower()
        df = df.dropna(subset=["emp_id", "month"])

        # Numeric validation
        for col in ["basic_salary", "bonus", "deductions", "net_salary"]:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

        # No negative salaries
        df = df[df["basic_salary"] > 0]

        # Clean month column
        df["month"] = pd.to_datetime(df["month"], errors="coerce")
        df = df.dropna(subset=["month"])
        df["month"] = df["month"].dt.strftime("%Y-%m-%d")

        log.info(f"  {len(df)} payroll records ready.")
        return df

    def clean_attendance(self, df):
        log.info("Cleaning attendance...")
        df = df.copy()
        df.columns = df.columns.str.strip().str.lower()
        df = df.dropna(subset=["emp_id", "work_date"])

        df["work_date"] = pd.to_datetime(df["work_date"], errors="coerce")
        df = df.dropna(subset=["work_date"])
        df["work_date"] = df["work_date"].dt.strftime("%Y-%m-%d")

        df["overtime_hours"] = pd.to_numeric(
            df["overtime_hours"], errors="coerce"
        ).fillna(0)

        # Replace NaN in time fields with None for MySQL
        df["check_in"]  = df["check_in"].where(df["check_in"].notna(), None)
        df["check_out"] = df["check_out"].where(df["check_out"].notna(), None)

        log.info(f"  {len(df)} attendance records ready.")
        return df

    def clean_performance(self, df):
        log.info("Cleaning performance...")
        df = df.copy()
        df.columns = df.columns.str.strip().str.lower()
        df = df.dropna(subset=["emp_id"])

        df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
        df["rating"] = df["rating"].clip(1.0, 5.0)  # rating must be 1-5

        df["goals_met"] = pd.to_numeric(
            df["goals_met"], errors="coerce"
        ).fillna(0).astype(int)

        df["review_date"] = pd.to_datetime(
            df["review_date"], errors="coerce"
        ).dt.strftime("%Y-%m-%d")

        log.info(f"  {len(df)} performance records ready.")
        return df

    def clean_expenses(self, df):
        log.info("Cleaning expenses...")
        df = df.copy()
        df.columns = df.columns.str.strip().str.lower()
        df = df.dropna(subset=["dept_id", "amount"])

        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
        df = df[df["amount"] > 0]

        df["expense_date"] = pd.to_datetime(
            df["expense_date"], errors="coerce"
        ).dt.strftime("%Y-%m-%d")

        log.info(f"  {len(df)} expense records ready.")
        return df


# ══════════════════════════════════════════════════════════
# LOADER
# ══════════════════════════════════════════════════════════
class DataLoader:
    def __init__(self, db: DatabaseHandler):
        self.db = db

    def load_departments(self, df):
        self.db.clear_table("departments")
        query = """INSERT INTO departments
                   (dept_id, dept_name, dept_head, location, budget)
                   VALUES (%s, %s, %s, %s, %s)"""
        rows = [
            (r.dept_id, r.dept_name, r.dept_head, r.location, r.budget)
            for r in df.itertuples(index=False)
        ]
        self.db.executemany(query, rows)
        log.info(f"  Loaded {len(rows)} departments.")

    def load_employees(self, df):
        self.db.clear_table("employees")
        query = """INSERT INTO employees
                   (emp_id, emp_code, full_name, email, phone,
                    dept_id, job_title, employment_type, hire_date, status)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
        rows = [
            (r.emp_id, r.emp_code, r.full_name, r.email, r.phone,
             r.dept_id, r.job_title, r.employment_type, r.hire_date, r.status)
            for r in df.itertuples(index=False)
        ]
        self.db.executemany(query, rows)
        log.info(f"  Loaded {len(rows)} employees.")

    def load_payroll(self, df):
        self.db.clear_table("payroll")
        query = """INSERT INTO payroll
                   (payroll_id, emp_id, month, basic_salary,
                    bonus, deductions, net_salary, payment_status)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"""
        rows = [
            (r.payroll_id, r.emp_id, r.month, r.basic_salary,
             r.bonus, r.deductions, r.net_salary, r.payment_status)
            for r in df.itertuples(index=False)
        ]
        self.db.executemany(query, rows)
        log.info(f"  Loaded {len(rows)} payroll records.")

    def load_attendance(self, df):
        self.db.clear_table("attendance")
        query = """INSERT INTO attendance
                   (attendance_id, emp_id, work_date, status,
                    check_in, check_out, overtime_hours)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)"""
        rows = [
            (r.attendance_id, r.emp_id, r.work_date, r.status,
             r.check_in, r.check_out, r.overtime_hours)
            for r in df.itertuples(index=False)
        ]
        self.db.executemany(query, rows)
        log.info(f"  Loaded {len(rows)} attendance records.")

    def load_performance(self, df):
        self.db.clear_table("performance")
        query = """INSERT INTO performance
                   (review_id, emp_id, review_period, rating,
                    goals_met, reviewer, comments, review_date)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"""
        rows = [
            (r.review_id, r.emp_id, r.review_period, r.rating,
             r.goals_met, r.reviewer, r.comments, r.review_date)
            for r in df.itertuples(index=False)
        ]
        self.db.executemany(query, rows)
        log.info(f"  Loaded {len(rows)} performance records.")

    def load_expenses(self, df):
        self.db.clear_table("expenses")
        query = """INSERT INTO expenses
                   (expense_id, dept_id, expense_date, category,
                    amount, description, approved_by)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)"""
        rows = [
            (r.expense_id, r.dept_id, r.expense_date, r.category,
             r.amount, r.description, r.approved_by)
            for r in df.itertuples(index=False)
        ]
        self.db.executemany(query, rows)
        log.info(f"  Loaded {len(rows)} expense records.")


# ══════════════════════════════════════════════════════════
# MAIN PIPELINE
# ══════════════════════════════════════════════════════════
def run_pipeline():
    log.info("═" * 50)
    log.info("WORKFORCE ANALYTICS — INGESTION PIPELINE")
    log.info("═" * 50)

    # Step 1: Read Excel
    log.info("Reading Excel file...")
    sheets = pd.read_excel(EXCEL_PATH, sheet_name=None)
    log.info(f"  Sheets found: {list(sheets.keys())}")

    # Step 2: Clean
    cleaner = DataCleaner()
    dept_df   = cleaner.clean_departments(sheets["Departments"])
    emp_df    = cleaner.clean_employees(sheets["Employees"])
    pay_df    = cleaner.clean_payroll(sheets["Payroll"])
    att_df    = cleaner.clean_attendance(sheets["Attendance"])
    perf_df   = cleaner.clean_performance(sheets["Performance"])
    exp_df    = cleaner.clean_expenses(sheets["Expenses"])

    # Step 3: Load into MySQL
    db = DatabaseHandler(DB_CONFIG)
    db.connect()

    loader = DataLoader(db)
    log.info("Loading into MySQL...")
    loader.load_departments(dept_df)
    loader.load_employees(emp_df)
    loader.load_payroll(pay_df)
    loader.load_attendance(att_df)
    loader.load_performance(perf_df)
    loader.load_expenses(exp_df)

    db.disconnect()

    log.info("═" * 50)
    log.info("Pipeline complete. All data loaded successfully.")
    log.info("═" * 50)


if __name__ == "__main__":
    run_pipeline()