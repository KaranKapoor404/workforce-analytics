import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from sqlalchemy import create_engine
from sklearn.linear_model import LinearRegression
import os
import logging
import warnings
warnings.filterwarnings("ignore", category=UserWarning)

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
FORECAST_MONTHS = 6

COLORS = {
    "actual":     "#2980B9",
    "forecast":   "#E74C3C",
    "confidence": "#F1948A",
    "line":       "#2C3E50",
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
# FORECASTER
# ══════════════════════════════════════════════════════════
class PayrollForecaster:

    def __init__(self, forecast_months: int = FORECAST_MONTHS):
        self.forecast_months = forecast_months
        self.model           = LinearRegression()

    def prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Aggregate paid payroll by month.
        Add a numeric time index for regression.
        """
        df = df.copy()
        df["month"] = pd.to_datetime(df["month"])
        monthly = (
            df[df["payment_status"] == "Paid"]
            .groupby("month")["net_salary"]
            .sum()
            .reset_index()
            .sort_values("month")
        )
        monthly.columns = ["month", "total_payroll"]

        # Numeric index: 0, 1, 2, ... for regression
        monthly["t"] = np.arange(len(monthly))
        return monthly

    def fit(self, monthly: pd.DataFrame):
        """Fit linear regression on historical data."""
        X = monthly[["t"]]
        y = monthly["total_payroll"]
        self.model.fit(X, y)
        monthly["fitted"] = self.model.predict(X)
        r2 = self.model.score(X, y)
        log.info(f"  Model R² = {r2:.4f}")
        log.info(f"  Slope    = ₹{self.model.coef_[0]:,.0f} / month")
        log.info(f"  Intercept= ₹{self.model.intercept_:,.0f}")
        return monthly, r2

    def forecast(self, monthly: pd.DataFrame) -> pd.DataFrame:
        """Generate future month predictions with confidence band."""
        last_t     = monthly["t"].max()
        last_month = monthly["month"].max()

        future_t      = np.arange(last_t + 1, last_t + 1 + self.forecast_months)
        future_months = pd.date_range(
            start=last_month + pd.DateOffset(months=1),
            periods=self.forecast_months,
            freq="MS"
        )

        predicted = self.model.predict(future_t.reshape(-1, 1))

        # Simple confidence band: ±1 std of residuals
        residuals = monthly["total_payroll"] - monthly["fitted"]
        std_err   = residuals.std()

        future_df = pd.DataFrame({
            "month":        future_months,
            "t":            future_t,
            "forecast":     predicted,
            "lower_bound":  predicted - 1.96 * std_err,
            "upper_bound":  predicted + 1.96 * std_err,
        })

        log.info(f"  Forecast generated for {self.forecast_months} months.")
        return future_df

    def department_forecast(self) -> pd.DataFrame:
        """
        Per-department payroll trend + forecast for next period.
        Uses same linear model per department.
        """
        df = fetch("""
            SELECT p.month, p.net_salary, p.payment_status, d.dept_name
            FROM payroll p
            JOIN employees e   ON p.emp_id  = e.emp_id
            JOIN departments d ON e.dept_id = d.dept_id
        """)

        df["month"] = pd.to_datetime(df["month"])
        results = []

        for dept in df["dept_name"].unique():
            dept_df = df[(df["dept_name"] == dept) &
                         (df["payment_status"] == "Paid")]
            monthly = (
                dept_df.groupby("month")["net_salary"]
                .sum()
                .reset_index()
                .sort_values("month")
            )
            monthly["t"] = np.arange(len(monthly))

            if len(monthly) < 3:
                continue

            m = LinearRegression()
            m.fit(monthly[["t"]], monthly["net_salary"])

            last_t      = monthly["t"].max()
            next_t      = last_t + 1
            next_pred   = m.predict([[next_t]])[0]
            r2          = m.score(monthly[["t"]], monthly["net_salary"])

            results.append({
                "dept_name":        dept,
                "avg_monthly_cost": round(monthly["net_salary"].mean(), 0),
                "trend_slope":      round(m.coef_[0], 0),
                "next_month_forecast": round(next_pred, 0),
                "model_r2":         round(r2, 4),
            })

        return pd.DataFrame(results).sort_values(
            "next_month_forecast", ascending=False)


# ══════════════════════════════════════════════════════════
# VISUALIZER
# ══════════════════════════════════════════════════════════
class ForecastVisualizer:

    def __init__(self, charts_path):
        self.path = charts_path
        os.makedirs(charts_path, exist_ok=True)

    def save(self, fig, filename):
        p = os.path.join(self.path, filename)
        fig.savefig(p, dpi=150, bbox_inches="tight")
        plt.close(fig)
        log.info(f"  Chart saved: {p}")

    def forecast_chart(self, monthly: pd.DataFrame,
                       future_df: pd.DataFrame, r2: float):
        fig, ax = plt.subplots(figsize=(14, 6))
        fig.patch.set_facecolor("#F4F6F7")
        ax.set_facecolor("#FDFEFE")
        ax.spines[["top", "right"]].set_visible(False)

        # Actual
        ax.plot(monthly["month"], monthly["total_payroll"],
                color=COLORS["actual"], linewidth=2,
                marker="o", markersize=4, label="Actual Payroll")

        # Fitted trend line
        ax.plot(monthly["month"], monthly["fitted"],
                color=COLORS["line"], linewidth=1.5,
                linestyle="--", alpha=0.7, label="Trend (fitted)")

        # Forecast
        ax.plot(future_df["month"], future_df["forecast"],
                color=COLORS["forecast"], linewidth=2.5,
                marker="s", markersize=6, label="Forecast")

        # Confidence band
        ax.fill_between(
            future_df["month"],
            future_df["lower_bound"],
            future_df["upper_bound"],
            color=COLORS["confidence"], alpha=0.3,
            label="95% Confidence Band"
        )

        # Divider line
        ax.axvline(monthly["month"].max(), color="grey",
                   linewidth=1, linestyle=":", alpha=0.7)

        ax.yaxis.set_major_formatter(mticker.FuncFormatter(
            lambda x, _: f"₹{x/1_000_000:.1f}M"))
        ax.set_xlabel("Month", color=COLORS["line"])
        ax.set_ylabel("Total Net Payroll (₹)", color=COLORS["line"])
        ax.set_title(
            f"Payroll Forecast — Next {FORECAST_MONTHS} Months  (R² = {r2:.3f})",
            fontsize=14, fontweight="bold", color=COLORS["line"], pad=15
        )
        ax.legend(fontsize=9)
        plt.xticks(rotation=45, ha="right", fontsize=8)
        self.save(fig, "11_payroll_forecast.png")

    def dept_forecast_chart(self, dept_df: pd.DataFrame):
        fig, ax = plt.subplots(figsize=(11, 5))
        fig.patch.set_facecolor("#F4F6F7")
        ax.set_facecolor("#FDFEFE")
        ax.spines[["top", "right"]].set_visible(False)

        colors = ["#2980B9","#27AE60","#E67E22","#8E44AD","#E74C3C","#16A085"]
        bars = ax.barh(dept_df["dept_name"],
                       dept_df["next_month_forecast"],
                       color=colors[:len(dept_df)])
        ax.bar_label(bars,
                     labels=[f"₹{v/1_000_000:.2f}M"
                             for v in dept_df["next_month_forecast"]],
                     padding=5, color=COLORS["line"], fontsize=9)
        ax.xaxis.set_major_formatter(mticker.FuncFormatter(
            lambda x, _: f"₹{x/1_000_000:.1f}M"))
        ax.set_xlabel("Forecasted Payroll (₹)", color=COLORS["line"])
        ax.set_title("Next Month Payroll Forecast by Department",
                     fontsize=14, fontweight="bold",
                     color=COLORS["line"], pad=15)
        self.save(fig, "12_dept_payroll_forecast.png")


# ══════════════════════════════════════════════════════════
# REPORT EXPORTER
# ══════════════════════════════════════════════════════════
def export_forecast_report(monthly, future_df, dept_df):
    os.makedirs(REPORTS_PATH, exist_ok=True)
    path = os.path.join(REPORTS_PATH, "forecast_report.xlsx")

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        monthly[["month","total_payroll","fitted"]].to_excel(
            writer, sheet_name="Historical + Trend", index=False)
        future_df[["month","forecast","lower_bound","upper_bound"]].to_excel(
            writer, sheet_name="6-Month Forecast", index=False)
        dept_df.to_excel(
            writer, sheet_name="Dept Forecast", index=False)

    log.info(f"Forecast report saved: {path}")


# ══════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════
def run_forecaster():
    log.info("═" * 50)
    log.info("WORKFORCE ANALYTICS — FORECASTER")
    log.info("═" * 50)

    # Pull payroll data
    df = fetch("""
        SELECT month, net_salary, payment_status
        FROM payroll
    """)

    forecaster  = PayrollForecaster()
    visualizer  = ForecastVisualizer(CHARTS_PATH)

    # Overall forecast
    log.info("Fitting overall payroll model...")
    monthly       = forecaster.prepare_data(df)
    monthly, r2   = forecaster.fit(monthly)
    future_df     = forecaster.forecast(monthly)

    # Department forecast
    log.info("Running department-level forecasts...")
    dept_df = forecaster.department_forecast()

    # Print results
    print("\n── 6-Month Payroll Forecast ──")
    print(future_df[["month","forecast","lower_bound","upper_bound"]]
          .to_string(index=False))

    print("\n── Department Forecast (Next Month) ──")
    print(dept_df.to_string(index=False))

    # Charts
    visualizer.forecast_chart(monthly, future_df, r2)
    visualizer.dept_forecast_chart(dept_df)

    # Export
    export_forecast_report(monthly, future_df, dept_df)

    log.info("Forecasting complete.")


if __name__ == "__main__":
    run_forecaster()