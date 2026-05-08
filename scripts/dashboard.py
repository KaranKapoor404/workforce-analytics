import pandas as pd
import matplotlib
matplotlib.use("Agg")  # non-interactive backend, works without a display
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from sqlalchemy import create_engine
import os
import logging

# ── LOGGING ───────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

# ── CONFIG ────────────────────────────────────────────────
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "",
    "database": "workforce_analytics"
}

CHARTS_PATH = "../output/charts/"
STYLE_COLOR  = "#2C3E50"
ACCENT       = "#2980B9"
COLORS       = ["#2980B9","#27AE60","#E67E22","#8E44AD","#E74C3C","#16A085"]


# ── DB ────────────────────────────────────────────────────
def get_engine():
    c = DB_CONFIG
    return create_engine(
        f"mysql+mysqlconnector://{c['user']}:{c['password']}@{c['host']}/{c['database']}"
    )

def fetch(query):
    with get_engine().connect() as conn:
        return pd.read_sql(query, conn)


# ── HELPERS ───────────────────────────────────────────────
def save(fig, filename):
    os.makedirs(CHARTS_PATH, exist_ok=True)
    path = os.path.join(CHARTS_PATH, filename)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    log.info(f"Saved: {path}")


def styled_fig(w=10, h=5):
    fig, ax = plt.subplots(figsize=(w, h))
    fig.patch.set_facecolor("#F4F6F7")
    ax.set_facecolor("#FDFEFE")
    ax.spines[["top","right"]].set_visible(False)
    ax.tick_params(colors=STYLE_COLOR)
    return fig, ax


# ══════════════════════════════════════════════════════════
# CHART 1 — Average Salary by Department (horizontal bar)
# ══════════════════════════════════════════════════════════
def chart_salary_by_dept():
    df = fetch("""
        SELECT d.dept_name,
               ROUND(AVG(p.basic_salary), 0) AS avg_salary
        FROM payroll p
        JOIN employees e  ON p.emp_id  = e.emp_id
        JOIN departments d ON e.dept_id = d.dept_id
        GROUP BY d.dept_name
        ORDER BY avg_salary
    """)

    fig, ax = styled_fig(10, 5)
    bars = ax.barh(df["dept_name"], df["avg_salary"], color=COLORS[:len(df)])
    ax.bar_label(bars, fmt="₹{:,.0f}", padding=5, color=STYLE_COLOR, fontsize=9)
    ax.set_xlabel("Average Basic Salary (₹)", color=STYLE_COLOR)
    ax.set_title("Average Salary by Department", fontsize=14,
                 fontweight="bold", color=STYLE_COLOR, pad=15)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(
        lambda x, _: f"₹{x/1000:.0f}K"))
    save(fig, "01_salary_by_dept.png")


# ══════════════════════════════════════════════════════════
# CHART 2 — Attrition Rate by Department (bar)
# ══════════════════════════════════════════════════════════
def chart_attrition():
    df = fetch("""
        SELECT d.dept_name,
               ROUND(
                   SUM(CASE WHEN e.status = 'Terminated' THEN 1 ELSE 0 END)
                   / COUNT(e.emp_id) * 100, 1
               ) AS attrition_rate
        FROM employees e
        JOIN departments d ON e.dept_id = d.dept_id
        GROUP BY d.dept_name
        ORDER BY attrition_rate DESC
    """)

    fig, ax = styled_fig(10, 5)
    bars = ax.bar(df["dept_name"], df["attrition_rate"], color=COLORS[:len(df)],
                  width=0.5)
    ax.bar_label(bars, fmt="%.1f%%", padding=4, color=STYLE_COLOR, fontsize=9)
    ax.set_ylabel("Attrition Rate (%)", color=STYLE_COLOR)
    ax.set_title("Attrition Rate by Department", fontsize=14,
                 fontweight="bold", color=STYLE_COLOR, pad=15)
    ax.set_ylim(0, df["attrition_rate"].max() * 1.3)
    save(fig, "02_attrition_by_dept.png")


# ══════════════════════════════════════════════════════════
# CHART 3 — Monthly Payroll Trend (line)
# ══════════════════════════════════════════════════════════
def chart_payroll_trend():
    df = fetch("""
        SELECT DATE_FORMAT(month, '%Y-%m') AS month,
               ROUND(SUM(net_salary), 0)   AS total_payroll
        FROM payroll
        WHERE payment_status = 'Paid'
        GROUP BY DATE_FORMAT(month, '%Y-%m')
        ORDER BY month
    """)

    fig, ax = styled_fig(13, 5)
    ax.plot(df["month"], df["total_payroll"], marker="o", color=ACCENT,
            linewidth=2, markersize=5)
    ax.fill_between(df["month"], df["total_payroll"], alpha=0.12, color=ACCENT)
    ax.set_xlabel("Month", color=STYLE_COLOR)
    ax.set_ylabel("Total Net Payroll (₹)", color=STYLE_COLOR)
    ax.set_title("Monthly Payroll Trend (Paid)", fontsize=14,
                 fontweight="bold", color=STYLE_COLOR, pad=15)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(
        lambda x, _: f"₹{x/1_000_000:.1f}M"))
    plt.xticks(rotation=45, ha="right", fontsize=8)
    save(fig, "03_monthly_payroll_trend.png")


# ══════════════════════════════════════════════════════════
# CHART 4 — Attendance Rate by Department (horizontal bar)
# ══════════════════════════════════════════════════════════
def chart_attendance():
    df = fetch("""
        SELECT d.dept_name,
               ROUND(
                   COUNT(CASE WHEN a.status = 'Present' THEN 1 END)
                   / COUNT(*) * 100, 1
               ) AS attendance_rate
        FROM attendance a
        JOIN employees e  ON a.emp_id  = e.emp_id
        JOIN departments d ON e.dept_id = d.dept_id
        GROUP BY d.dept_name
        ORDER BY attendance_rate
    """)

    fig, ax = styled_fig(10, 5)
    bars = ax.barh(df["dept_name"], df["attendance_rate"], color=COLORS[:len(df)])
    ax.bar_label(bars, fmt="%.1f%%", padding=4, color=STYLE_COLOR, fontsize=9)
    ax.set_xlabel("Attendance Rate (%)", color=STYLE_COLOR)
    ax.set_title("Attendance Rate by Department", fontsize=14,
                 fontweight="bold", color=STYLE_COLOR, pad=15)
    ax.set_xlim(0, 110)
    save(fig, "04_attendance_by_dept.png")


# ══════════════════════════════════════════════════════════
# CHART 5 — Average Performance Rating by Department (bar)
# ══════════════════════════════════════════════════════════
def chart_performance():
    df = fetch("""
        SELECT d.dept_name,
               ROUND(AVG(pf.rating), 2) AS avg_rating
        FROM performance pf
        JOIN employees e  ON pf.emp_id  = e.emp_id
        JOIN departments d ON e.dept_id = d.dept_id
        GROUP BY d.dept_name
        ORDER BY avg_rating DESC
    """)

    fig, ax = styled_fig(10, 5)
    bars = ax.bar(df["dept_name"], df["avg_rating"], color=COLORS[:len(df)],
                  width=0.5)
    ax.bar_label(bars, fmt="%.2f", padding=4, color=STYLE_COLOR, fontsize=9)
    ax.set_ylabel("Average Rating (1–5)", color=STYLE_COLOR)
    ax.set_title("Average Performance Rating by Department", fontsize=14,
                 fontweight="bold", color=STYLE_COLOR, pad=15)
    ax.set_ylim(0, 6)
    ax.axhline(y=3.0, color="#E74C3C", linewidth=1, linestyle="--",
               label="Baseline (3.0)")
    ax.legend(fontsize=9)
    save(fig, "05_performance_by_dept.png")


# ══════════════════════════════════════════════════════════
# CHART 6 — Expense Distribution by Category (pie)
# ══════════════════════════════════════════════════════════
def chart_expenses():
    df = fetch("""
        SELECT category,
               ROUND(SUM(amount), 0) AS total_spent
        FROM expenses
        GROUP BY category
        ORDER BY total_spent DESC
    """)

    fig, ax = plt.subplots(figsize=(8, 8))
    fig.patch.set_facecolor("#F4F6F7")
    wedges, texts, autotexts = ax.pie(
        df["total_spent"],
        labels=df["category"],
        autopct="%1.1f%%",
        colors=COLORS,
        startangle=140,
        pctdistance=0.82
    )
    for t in autotexts:
        t.set_fontsize(9)
    ax.set_title("Total Expense Distribution by Category", fontsize=14,
                 fontweight="bold", color=STYLE_COLOR, pad=20)
    save(fig, "06_expense_distribution.png")


# ══════════════════════════════════════════════════════════
# CHART 7 — Overtime Hours by Department (bar)
# ══════════════════════════════════════════════════════════
def chart_overtime():
    df = fetch("""
        SELECT d.dept_name,
               ROUND(AVG(a.overtime_hours), 2) AS avg_overtime
        FROM attendance a
        JOIN employees e  ON a.emp_id  = e.emp_id
        JOIN departments d ON e.dept_id = d.dept_id
        WHERE a.status = 'Present'
        GROUP BY d.dept_name
        ORDER BY avg_overtime DESC
    """)

    fig, ax = styled_fig(10, 5)
    bars = ax.bar(df["dept_name"], df["avg_overtime"], color=COLORS[:len(df)],
                  width=0.5)
    ax.bar_label(bars, fmt="%.2f hrs", padding=4, color=STYLE_COLOR, fontsize=9)
    ax.set_ylabel("Avg Overtime Hours / Day", color=STYLE_COLOR)
    ax.set_title("Average Overtime Hours by Department", fontsize=14,
                 fontweight="bold", color=STYLE_COLOR, pad=15)
    save(fig, "07_overtime_by_dept.png")


# ══════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════
def run_dashboard():
    log.info("═" * 50)
    log.info("WORKFORCE ANALYTICS — DASHBOARD")
    log.info("═" * 50)

    chart_salary_by_dept()
    chart_attrition()
    chart_payroll_trend()
    chart_attendance()
    chart_performance()
    chart_expenses()
    chart_overtime()

    log.info("═" * 50)
    log.info("All 7 charts saved to output/charts/")
    log.info("═" * 50)


if __name__ == "__main__":
    run_dashboard()