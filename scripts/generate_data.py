import pandas as pd
import numpy as np
from faker import Faker
from datetime import date, timedelta
import random
import os

fake = Faker('en_IN')  # Indian locale for realistic names
random.seed(42)
np.random.seed(42)

# ── CONFIG ──────────────────────────────────────────────
OUTPUT_PATH = "../data/raw/"
NUM_EMPLOYEES = 150
START_DATE = date(2022, 1, 1)
END_DATE = date(2024, 12, 31)

DEPARTMENTS = {
    "Engineering":    {"head": "Rajesh Sharma",   "location": "Noida",   "budget": 5000000},
    "HR":             {"head": "Priya Mehta",      "location": "Delhi",   "budget": 1500000},
    "Finance":        {"head": "Amit Gupta",       "location": "Gurgaon", "budget": 2000000},
    "Sales":          {"head": "Sunita Rao",       "location": "Delhi",   "budget": 3000000},
    "Operations":     {"head": "Vikram Singh",     "location": "Noida",   "budget": 2500000},
    "Marketing":      {"head": "Neha Joshi",       "location": "Gurgaon", "budget": 1800000},
}

SALARY_RANGES = {
    "Engineering": (60000, 150000),
    "HR":          (40000, 80000),
    "Finance":     (50000, 120000),
    "Sales":       (35000, 90000),
    "Operations":  (40000, 85000),
    "Marketing":   (45000, 95000),
}

JOB_TITLES = {
    "Engineering": ["Software Engineer", "Senior Engineer", "Tech Lead", "DevOps Engineer"],
    "HR":          ["HR Executive", "HR Manager", "Recruiter", "HR Business Partner"],
    "Finance":     ["Financial Analyst", "Accountant", "Finance Manager", "Auditor"],
    "Sales":       ["Sales Executive", "Account Manager", "Sales Lead", "BD Manager"],
    "Operations":  ["Operations Analyst", "Operations Manager", "Process Lead", "Coordinator"],
    "Marketing":   ["Marketing Analyst", "Content Strategist", "SEO Specialist", "Brand Manager"],
}
# ────────────────────────────────────────────────────────


def random_date(start, end):
    return start + timedelta(days=random.randint(0, (end - start).days))


# ── 1. DEPARTMENTS ───────────────────────────────────────
def generate_departments():
    rows = []
    for i, (dept, info) in enumerate(DEPARTMENTS.items(), start=1):
        rows.append({
            "dept_id":   i,
            "dept_name": dept,
            "dept_head": info["head"],
            "location":  info["location"],
            "budget":    info["budget"],
        })
    return pd.DataFrame(rows)


# ── 2. EMPLOYEES ─────────────────────────────────────────
def generate_employees(dept_df):
    dept_names = list(DEPARTMENTS.keys())
    rows = []
    for i in range(1, NUM_EMPLOYEES + 1):
        dept_name = random.choice(dept_names)
        dept_id   = dept_df[dept_df["dept_name"] == dept_name]["dept_id"].values[0]
        rows.append({
            "emp_id":          i,
            "emp_code":        f"EMP{i:04d}",
            "full_name":       fake.name(),
            "email":           fake.email(),
            "phone":           fake.phone_number(),
            "dept_id":         dept_id,
            "dept_name":       dept_name,
            "job_title":       random.choice(JOB_TITLES[dept_name]),
            "employment_type": random.choices(
                                   ["Full-Time", "Part-Time", "Contract"],
                                   weights=[75, 15, 10])[0],
            "hire_date":       random_date(START_DATE, END_DATE),
            "status":          random.choices(
                                   ["Active", "Inactive", "Terminated"],
                                   weights=[80, 10, 10])[0],
        })
    return pd.DataFrame(rows)


# ── 3. PAYROLL ───────────────────────────────────────────
def generate_payroll(emp_df):
    rows = []
    payroll_id = 1
    months = pd.date_range("2023-01-01", "2024-12-01", freq="MS")

    for _, emp in emp_df.iterrows():
        dept      = emp["dept_name"]
        low, high = SALARY_RANGES[dept]
        base_sal  = round(random.uniform(low, high), 2)

        for month in months:
            bonus      = round(random.uniform(0, base_sal * 0.2), 2)
            deductions = round(random.uniform(base_sal * 0.05, base_sal * 0.15), 2)
            net        = round(base_sal + bonus - deductions, 2)

            # Inject anomaly: random salary spike for ~3% of records
            if random.random() < 0.03:
                net = round(net * random.uniform(3, 5), 2)  # suspicious spike

            rows.append({
                "payroll_id":     payroll_id,
                "emp_id":         emp["emp_id"],
                "month":          month.strftime("%Y-%m-%d"),
                "basic_salary":   base_sal,
                "bonus":          bonus,
                "deductions":     deductions,
                "net_salary":     net,
                "payment_status": random.choices(
                                      ["Paid", "Pending", "Failed"],
                                      weights=[88, 8, 4])[0],
            })
            payroll_id += 1

    return pd.DataFrame(rows)


# ── 4. ATTENDANCE ────────────────────────────────────────
def generate_attendance(emp_df):
    rows = []
    att_id  = 1
    # Only generate 3 months to keep file size manageable
    dates   = pd.date_range("2024-10-01", "2024-12-31", freq="B")  # business days

    for _, emp in emp_df.iterrows():
        for d in dates:
            status = random.choices(
                ["Present", "Absent", "Half-Day", "Leave"],
                weights=[80, 5, 10, 5])[0]

            check_in  = None
            check_out = None
            overtime  = 0

            if status == "Present":
                check_in  = f"{random.randint(8,10):02d}:{random.randint(0,59):02d}:00"
                check_out = f"{random.randint(17,21):02d}:{random.randint(0,59):02d}:00"
                overtime  = round(random.uniform(0, 3), 2)

            rows.append({
                "attendance_id":  att_id,
                "emp_id":         emp["emp_id"],
                "work_date":      d.strftime("%Y-%m-%d"),
                "status":         status,
                "check_in":       check_in,
                "check_out":      check_out,
                "overtime_hours": overtime,
            })
            att_id += 1

    return pd.DataFrame(rows)


# ── 5. PERFORMANCE ───────────────────────────────────────
def generate_performance(emp_df):
    rows = []
    review_id = 1
    periods   = ["Q1-2023", "Q2-2023", "Q3-2023", "Q4-2023",
                 "Q1-2024", "Q2-2024", "Q3-2024", "Q4-2024"]

    for _, emp in emp_df.iterrows():
        for period in random.sample(periods, k=random.randint(2, 4)):
            rows.append({
                "review_id":     review_id,
                "emp_id":        emp["emp_id"],
                "review_period": period,
                "rating":        round(random.uniform(1.0, 5.0), 1),
                "goals_met":     random.randint(40, 100),
                "reviewer":      fake.name(),
                "comments":      random.choice([
                                     "Excellent performance",
                                     "Needs improvement",
                                     "Meets expectations",
                                     "Exceeds targets consistently",
                                     "Below average output"]),
                "review_date":   random_date(date(2023, 1, 1), date(2024, 12, 31)),
            })
            review_id += 1

    return pd.DataFrame(rows)


# ── 6. EXPENSES ──────────────────────────────────────────
def generate_expenses(dept_df):
    rows = []
    exp_id     = 1
    categories = ["Travel", "Software", "Training", "Equipment",
                  "Marketing", "Office Supplies", "Utilities"]

    for _, dept in dept_df.iterrows():
        for _ in range(random.randint(30, 60)):
            rows.append({
                "expense_id":  exp_id,
                "dept_id":     dept["dept_id"],
                "expense_date": random_date(date(2023, 1, 1), date(2024, 12, 31)),
                "category":    random.choice(categories),
                "amount":      round(random.uniform(500, 50000), 2),
                "description": fake.sentence(nb_words=6),
                "approved_by": fake.name(),
            })
            exp_id += 1

    return pd.DataFrame(rows)


# ── MAIN ─────────────────────────────────────────────────
def main():
    os.makedirs(OUTPUT_PATH, exist_ok=True)
    print("Generating data...")

    dept_df   = generate_departments()
    emp_df    = generate_employees(dept_df)
    payroll_df   = generate_payroll(emp_df)
    attendance_df = generate_attendance(emp_df)
    perf_df   = generate_performance(emp_df)
    exp_df    = generate_expenses(dept_df)

    output_file = os.path.join(OUTPUT_PATH, "enterprise_data.xlsx")
    with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
        dept_df.to_excel(writer,       sheet_name="Departments", index=False)
        emp_df.to_excel(writer,        sheet_name="Employees",   index=False)
        payroll_df.to_excel(writer,    sheet_name="Payroll",     index=False)
        attendance_df.to_excel(writer, sheet_name="Attendance",  index=False)
        perf_df.to_excel(writer,       sheet_name="Performance", index=False)
        exp_df.to_excel(writer,        sheet_name="Expenses",    index=False)

    print(f"Done. File saved to: {output_file}")
    print(f"  Departments : {len(dept_df)}")
    print(f"  Employees   : {len(emp_df)}")
    print(f"  Payroll rows: {len(payroll_df)}")
    print(f"  Attendance  : {len(attendance_df)}")
    print(f"  Performance : {len(perf_df)}")
    print(f"  Expenses    : {len(exp_df)}")


if __name__ == "__main__":
    main()