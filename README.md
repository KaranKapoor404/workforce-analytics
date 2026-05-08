# Workforce Intelligence & Payroll Analytics Platform

> Enterprise-grade workforce analytics system built with Python, MySQL, pandas, and scikit-learn to automate HR/payroll ETL pipelines, business intelligence reporting, anomaly detection, and payroll forecasting.

![Python](https://img.shields.io/badge/Python-3.13-blue)
![MySQL](https://img.shields.io/badge/MySQL-8.0-orange)
![Pandas](https://img.shields.io/badge/Pandas-2.0-purple)
![Scikit-Learn](https://img.shields.io/badge/scikit--learn-ML-yellow)
![License](https://img.shields.io/badge/License-MIT-green)

---

# Overview

This project simulates an internal workforce intelligence platform used by HR, finance, and operations teams in enterprise environments.

The system ingests multi-sheet HR/payroll datasets, processes and validates records through a custom ETL pipeline, stores structured data in MySQL, generates automated business intelligence reports, detects suspicious payroll anomalies using statistical models, and forecasts future payroll costs using machine learning.

The platform was designed to replicate real-world internal analytics tooling rather than a traditional CRUD-style academic project.

---

# Key Highlights

* Built an end-to-end ETL pipeline (Excel → MySQL)
* Processed and analyzed 14,000+ enterprise workforce records
* Automated generation of analytics reports and visual dashboards
* Implemented statistical anomaly detection using:

  * Z-Score Analysis
  * Interquartile Range (IQR)
* Developed payroll forecasting engine using Linear Regression
* Built modular OOP-based architecture with centralized configuration and logging
* Entire platform executes through a single orchestrated pipeline runner

---

# System Architecture

```text
Raw Excel Data
       │
       ▼
ETL Ingestion Pipeline
       │
       ▼
MySQL Relational Database
       │
 ┌──────────────┬──────────────┬──────────────┐
 ▼              ▼              ▼
Analytics    Anomaly       Forecasting
 Engine      Detection        Engine
 │              │              │
 └───────┬──────┴──────┬───────┘
         ▼             ▼
 Automated Reports + Visualization Dashboard
```

---

# Tech Stack

| Category              | Technology                         |
| --------------------- | ---------------------------------- |
| Language              | Python 3.13                        |
| Database              | MySQL 8.0                          |
| Data Processing       | pandas, numpy                      |
| Visualization         | matplotlib                         |
| Machine Learning      | scikit-learn                       |
| Database Connectivity | SQLAlchemy, mysql-connector-python |
| File Handling         | openpyxl                           |
| Architecture Style    | Modular OOP                        |

---

# Core Modules

## 1. ETL & Data Engineering Pipeline

The ingestion pipeline:

* Reads multi-sheet Excel datasets
* Validates schema consistency
* Handles missing values and duplicates
* Cleans and standardizes workforce data
* Loads normalized records into MySQL

### Database Schema Includes

* Employees
* Departments
* Payroll
* Attendance
* Performance
* Expenses

---

## 2. Business Analytics Engine

Automatically generates workforce intelligence reports including:

* Salary distribution by department
* Attrition analysis
* Attendance tracking
* Overtime analytics
* Payroll cost trends
* Department expense breakdown
* Top and bottom performer analysis
* Performance rating summaries

Reports are exported directly to Excel workbooks.

---

## 3. Statistical Anomaly Detection

Implemented dual-method anomaly detection to identify suspicious payroll records.

### Z-Score Detection

Flags payroll values exceeding 3 standard deviations from employee historical averages.

### IQR Detection

Detects statistical outliers using interquartile range boundaries.

### Combined Suspicion Layer

Records flagged by both models are marked as high-risk anomalies.

### Detection Results

| Method       | Flagged Records |
| ------------ | --------------- |
| Z-Score      | ~84             |
| IQR          | ~214            |
| Both Methods | ~83             |

---

# Forecasting Engine

Built a payroll forecasting system using Linear Regression to predict future workforce costs.

### Features

* 6-month payroll forecasting
* Department-level trend projections
* Confidence interval estimation
* R² model evaluation
* Forecast visualization charts

---

# Engineering & Software Design

The project was engineered using production-style practices:

* Centralized configuration management
* Reusable database connectors
* Modular architecture
* Centralized logging system
* Automated pipeline orchestration
* Exception handling
* Runtime monitoring
* Single-command execution pipeline

---

# Project Structure

```text
workforce-analytics/
│
├── config/
│   ├── __init__.py
│   ├── config.py
│   └── logger.py
│
├── data/
│   └── raw/
│
├── output/
│   ├── charts/
│   ├── reports/
│   └── logs/
│
├── scripts/
│   ├── generate_data.py
│   ├── ingestion_pipeline.py
│   ├── analytics_engine.py
│   ├── dashboard.py
│   ├── anomaly_detector.py
│   └── forecaster.py
│
├── run_pipeline.py
├── requirements.txt
└── README.md
```

# Installation

## Prerequisites

* Python 3.10+
* MySQL 8.0
* XAMPP (recommended for local MySQL setup)

---

## Setup Instructions

```bash
# Clone repository
git clone https://github.com/your-username/workforce-analytics.git

# Enter project directory
cd workforce-analytics

# Install dependencies
pip install -r requirements.txt
```

---

# Database Setup

Create a MySQL database:

```sql
CREATE DATABASE workforce_analytics;
```

Run the schema SQL scripts provided in the project.

---

# Running the Platform

## Generate Enterprise Dataset

```bash
python scripts/generate_data.py
```

## Execute Full Pipeline

```bash
python run_pipeline.py
```

---

# Sample Pipeline Output

```text
═══════════════════════════════════════════════════════
WORKFORCE ANALYTICS PLATFORM — FULL PIPELINE RUN
═══════════════════════════════════════════════════════

COMPLETED: Data Ingestion        in 3.16s
COMPLETED: Analytics Engine      in 0.28s
COMPLETED: Anomaly Detection     in 1.09s
COMPLETED: Payroll Forecasting   in 0.71s

═══════════════════════════════════════════════════════
ALL STAGES COMPLETE — Total Runtime: 9.91s
═══════════════════════════════════════════════════════
```

---
---

# Screenshots

### Salary Distribution by Department
![Salary by Department](assets/01_salary_by_dept.png)

### Expense Distribution by Category
![Expense Distribution](assets/06_expense_distribution.png)

### Anomaly Detection (IQR Method)
![IQR Anomalies](assets/09_iqr_anomalies.png)

### 6-Month Payroll Forecast
![Payroll Forecast](assets/11_payroll_forecast.png)

---

# Generated Outputs

## Reports

* Analytics report workbook
* Anomaly detection report
* Forecast report

## Visualizations

* Salary distribution charts
* Payroll trend analysis
* Forecast projections
* Attendance analytics
* Anomaly scatter plots
* Department performance dashboards

---

# Performance Metrics

| Metric                      | Value       |
| --------------------------- | ----------- |
| Workforce Records Processed | 14,403      |
| Employees Simulated         | 150         |
| Historical Payroll Window   | 24 Months   |
| Pipeline Runtime            | <10 Seconds |
| Forecast Horizon            | 6 Months    |
| Charts Generated            | 12          |
| Reports Exported            | 3           |

---

# Future Improvements

* Interactive Streamlit dashboard
* Role-based access system
* REST API integration
* Docker deployment
* Cloud database hosting
* Real-time streaming analytics
* Advanced ML forecasting models

---


# License

MIT License
