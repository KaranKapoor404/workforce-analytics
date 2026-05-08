import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from sqlalchemy import create_engine
import os
import logging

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

CHARTS_PATH  = "../output/charts/"
REPORTS_PATH = "../output/reports/"
ZSCORE_THRESHOLD = 3.0   # flag if z-score > 3
IQR_MULTIPLIER   = 1.5   # standard IQR fence

COLORS = {
    "normal":  "#2980B9",
    "anomaly": "#E74C3C",
    "line":    "#2C3E50",
}


# ── DB ────────────────────────────────────────────────────
def get_engine():
    c = DB_CONFIG
    return create_engine(
        f"mysql+mysqlconnector://{c['user']}:{c['password']}@{c['host']}/{c['database']}"
    )

def fetch(query):
    with get_engine().connect() as conn:
        return pd.read_sql(query, conn)


# ══════════════════════════════════════════════════════════
# ANOMALY DETECTOR
# ══════════════════════════════════════════════════════════
class AnomalyDetector:

    # ── 1. Z-SCORE METHOD ─────────────────────────────────
    def zscore_anomalies(self, df: pd.DataFrame,
                         col: str = "net_salary") -> pd.DataFrame:
        """
        Flag records where the value is more than ZSCORE_THRESHOLD
        standard deviations from the mean.
        Applied per-employee so each person's own history is the baseline.
        """
        log.info("Running Z-Score anomaly detection...")

        df = df.copy()
        df["z_score"] = df.groupby("emp_id")[col].transform(
            lambda x: (x - x.mean()) / x.std()
        )
        df["zscore_flag"] = df["z_score"].abs() > ZSCORE_THRESHOLD
        flagged = df[df["zscore_flag"]]
        log.info(f"  Z-Score flagged: {len(flagged)} records")
        return df, flagged

    # ── 2. IQR METHOD ─────────────────────────────────────
    def iqr_anomalies(self, df: pd.DataFrame,
                      col: str = "net_salary") -> pd.DataFrame:
        """
        Flag records outside Q1 - 1.5*IQR  or  Q3 + 1.5*IQR.
        Applied globally across all payroll records.
        """
        log.info("Running IQR anomaly detection...")

        df = df.copy()
        Q1  = df[col].quantile(0.25)
        Q3  = df[col].quantile(0.75)
        IQR = Q3 - Q1
        lower = Q1 - IQR_MULTIPLIER * IQR
        upper = Q3 + IQR_MULTIPLIER * IQR

        df["iqr_flag"] = (df[col] < lower) | (df[col] > upper)
        flagged = df[df["iqr_flag"]]
        log.info(f"  IQR bounds: ₹{lower:,.0f} – ₹{upper:,.0f}")
        log.info(f"  IQR flagged: {len(flagged)} records")
        return df, flagged, lower, upper

    # ── 3. COMBINED FLAG ──────────────────────────────────
    def combined_flags(self, zscore_df: pd.DataFrame,
                       iqr_df: pd.DataFrame) -> pd.DataFrame:
        """
        Records flagged by BOTH methods = highest suspicion.
        """
        both = zscore_df[zscore_df["zscore_flag"]].merge(
            iqr_df[iqr_df["iqr_flag"]][["payroll_id"]],
            on="payroll_id"
        )
        log.info(f"  Flagged by BOTH methods: {len(both)} records")
        return both


# ══════════════════════════════════════════════════════════
# VISUALIZER
# ══════════════════════════════════════════════════════════
class AnomalyVisualizer:

    def __init__(self, charts_path):
        self.path = charts_path
        os.makedirs(charts_path, exist_ok=True)

    def save(self, fig, filename):
        p = os.path.join(self.path, filename)
        fig.savefig(p, dpi=150, bbox_inches="tight")
        plt.close(fig)
        log.info(f"  Chart saved: {p}")

    # ── Scatter: net salary with anomalies highlighted ────
    def scatter_anomalies(self, df: pd.DataFrame, flag_col: str,
                          title: str, filename: str):
        fig, ax = plt.subplots(figsize=(13, 5))
        fig.patch.set_facecolor("#F4F6F7")
        ax.set_facecolor("#FDFEFE")
        ax.spines[["top","right"]].set_visible(False)

        normal  = df[~df[flag_col]]
        flagged = df[df[flag_col]]

        ax.scatter(normal.index,  normal["net_salary"],
                   color=COLORS["normal"],  alpha=0.4, s=8,  label="Normal")
        ax.scatter(flagged.index, flagged["net_salary"],
                   color=COLORS["anomaly"], alpha=0.9, s=25, label="Anomaly",
                   zorder=5)

        ax.yaxis.set_major_formatter(mticker.FuncFormatter(
            lambda x, _: f"₹{x/1000:.0f}K"))
        ax.set_xlabel("Record Index", color=COLORS["line"])
        ax.set_ylabel("Net Salary (₹)", color=COLORS["line"])
        ax.set_title(title, fontsize=14, fontweight="bold",
                     color=COLORS["line"], pad=15)
        ax.legend(fontsize=9)
        self.save(fig, filename)

    # ── Box plot: net salary distribution per department ──
    def boxplot_by_dept(self, df: pd.DataFrame, filename: str):
        depts = df["dept_name"].unique()
        data  = [df[df["dept_name"] == d]["net_salary"].values for d in depts]

        fig, ax = plt.subplots(figsize=(12, 6))
        fig.patch.set_facecolor("#F4F6F7")
        ax.set_facecolor("#FDFEFE")
        ax.spines[["top","right"]].set_visible(False)

        bp = ax.boxplot(data, labels=depts, patch_artist=True, notch=False)
        colors = ["#2980B9","#27AE60","#E67E22","#8E44AD","#E74C3C","#16A085"]
        for patch, color in zip(bp["boxes"], colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.6)

        ax.yaxis.set_major_formatter(mticker.FuncFormatter(
            lambda x, _: f"₹{x/1000:.0f}K"))
        ax.set_ylabel("Net Salary (₹)", color=COLORS["line"])
        ax.set_title("Salary Distribution by Department (with outliers)",
                     fontsize=14, fontweight="bold", color=COLORS["line"], pad=15)
        self.save(fig, filename)

    # ── IQR fence line chart ──────────────────────────────
    def iqr_fence_chart(self, df: pd.DataFrame,
                        lower: float, upper: float, filename: str):
        fig, ax = plt.subplots(figsize=(13, 5))
        fig.patch.set_facecolor("#F4F6F7")
        ax.set_facecolor("#FDFEFE")
        ax.spines[["top","right"]].set_visible(False)

        ax.scatter(df.index, df["net_salary"],
                   color=COLORS["normal"], alpha=0.3, s=6)
        ax.scatter(df[df["iqr_flag"]].index,
                   df[df["iqr_flag"]]["net_salary"],
                   color=COLORS["anomaly"], s=20, alpha=0.9,
                   label="IQR Anomaly", zorder=5)
        ax.axhline(upper, color="#E67E22", linewidth=1.5,
                   linestyle="--", label=f"Upper fence ₹{upper:,.0f}")
        ax.axhline(lower, color="#8E44AD", linewidth=1.5,
                   linestyle="--", label=f"Lower fence ₹{lower:,.0f}")

        ax.yaxis.set_major_formatter(mticker.FuncFormatter(
            lambda x, _: f"₹{x/1000:.0f}K"))
        ax.set_title("IQR Anomaly Detection — Net Salary",
                     fontsize=14, fontweight="bold", color=COLORS["line"], pad=15)
        ax.legend(fontsize=9)
        self.save(fig, filename)


# ══════════════════════════════════════════════════════════
# REPORT EXPORTER
# ══════════════════════════════════════════════════════════
def export_anomaly_report(zscore_flagged, iqr_flagged, both_flagged):
    os.makedirs(REPORTS_PATH, exist_ok=True)
    path = os.path.join(REPORTS_PATH, "anomaly_report.xlsx")

    cols = ["payroll_id", "emp_id", "month", "basic_salary",
            "net_salary", "dept_name"]

    def safe_cols(df):
        return df[[c for c in cols if c in df.columns]]

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        safe_cols(zscore_flagged).to_excel(
            writer, sheet_name="ZScore Anomalies", index=False)
        safe_cols(iqr_flagged).to_excel(
            writer, sheet_name="IQR Anomalies", index=False)
        safe_cols(both_flagged).to_excel(
            writer, sheet_name="Flagged by Both", index=False)

    log.info(f"Anomaly report saved: {path}")


# ══════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════
def run_anomaly_detection():
    log.info("═" * 50)
    log.info("WORKFORCE ANALYTICS — ANOMALY DETECTOR")
    log.info("═" * 50)

    # Pull payroll + department info
    df = fetch("""
        SELECT p.payroll_id, p.emp_id, p.month,
               p.basic_salary, p.net_salary, p.payment_status,
               d.dept_name
        FROM payroll p
        JOIN employees e   ON p.emp_id  = e.emp_id
        JOIN departments d ON e.dept_id = d.dept_id
    """)

    log.info(f"Loaded {len(df)} payroll records.")

    detector   = AnomalyDetector()
    visualizer = AnomalyVisualizer(CHARTS_PATH)

    # Run detection
    zscore_df, zscore_flagged           = detector.zscore_anomalies(df)
    iqr_df,    iqr_flagged, lower, upper = detector.iqr_anomalies(df)
    both_flagged                         = detector.combined_flags(zscore_df, iqr_df)

    # Charts
    visualizer.scatter_anomalies(
        zscore_df, "zscore_flag",
        "Z-Score Anomaly Detection — Net Salary",
        "08_zscore_anomalies.png"
    )
    visualizer.iqr_fence_chart(iqr_df, lower, upper, "09_iqr_anomalies.png")
    visualizer.boxplot_by_dept(df, "10_salary_boxplot.png")

    # Summary
    print(f"\n── Anomaly Summary ──")
    print(f"  Total records      : {len(df)}")
    print(f"  Z-Score flagged    : {len(zscore_flagged)}")
    print(f"  IQR flagged        : {len(iqr_flagged)}")
    print(f"  Flagged by BOTH    : {len(both_flagged)}")
    print(f"\n── Sample Z-Score Anomalies ──")
    print(zscore_flagged[["payroll_id","emp_id","month",
                           "net_salary","z_score"]].head(10).to_string(index=False))

    # Export report
    export_anomaly_report(zscore_flagged, iqr_flagged, both_flagged)

    log.info("Anomaly detection complete.")


if __name__ == "__main__":
    run_anomaly_detection()