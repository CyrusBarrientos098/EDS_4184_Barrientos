# WINDMETRICS

WINDMETRICS is a Flask-based research dashboard for **Statistical Analysis of Wind Turbine Power Curve Deviation Using SCADA Data**.

**Student:** CYRUS JUSTINE BARRIENTOS  
**Student ID:** TUPM-26-4184  
**Research Topic ID:** REN-01

## Project Overview

This project analyzes the relationship between actual wind turbine power output and the theoretical power curve using SCADA measurements. It provides statistical summaries, data cleaning, filtering, visualizations, and downloadable analysis results through a web-based dashboard.

## Dataset Information

**Dataset:** Wind Turbine SCADA Dataset  
**Source:** [Kaggle – Wind Turbine SCADA Dataset](https://www.kaggle.com/datasets/berkerisen/wind-turbine-scada-dataset)  
**File used:** `T1.csv`  
**Observation period:** January–December 2018  
**Sampling interval:** Approximately 10 minutes

### Dataset License and Distribution

The dataset's redistribution license has not been clearly established. The original CSV is therefore excluded from this GitHub repository. Users must obtain the dataset from its original source and confirm the applicable terms before redistributing it.

After obtaining the file, place it in:

`data/raw/T1.csv`

### Variables

| Variable | Description | Original unit/format |
|---|---|---|
| Date/Time | Timestamp of each observation | Date and time |
| LV ActivePower (kW) | Actual turbine power output | kW |
| Wind Speed (m/s) | Measured wind speed | m/s |
| Theoretical_Power_Curve (KWh) | Theoretical power curve value | KWh, as labeled in the source |
| Wind Direction (°) | Wind direction measurement | Degrees |

**Dataset limitation:** The source contains one turbine measurement stream and does not include a turbine ID column. Therefore, this project does not claim to compare multiple turbines. The theoretical power column retains its original source label; its unit interpretation should be confirmed before making direct unit-based comparisons.

## Implemented Requirements

- Animated Sign Up, Sign In, and signed-out confirmation pages.
- Flask-Login session authentication, Flask-SQLAlchemy, SQLite, and Flask-WTF CSRF protection.
- Email validation, password confirmation, duplicate-account prevention, and Werkzeug password hashing.
- Protected dashboard, results, methodology, analysis API, CSV export, static graph downloads, and animation downloads.
- Separate pipeline functions for loading, standardization, cleaning, filtering, analysis, visualization, and export.
- NumPy mean, median, sample standard deviation, variance, skewness, correlation, and IQR outlier assessment.
- Quarterly time-period comparison using the available 2018 observations.
- Cleaning summary with missing values, duplicates, invalid values, removed rows, and final row count.
- Five Plotly visualizations displayed inside the protected dashboard.
- Two playable Plotly animations with Play/Pause controls and self-contained HTML downloads.
- Matplotlib PNG/PDF downloads for static graphs.
- Date and wind-speed filtering, Results & Discussion page, Methodology page, and processed CSV export.
- Original dataset is preserved and is not overwritten by the analysis pipeline.

## Installation and Setup

### 1. Create and activate a virtual environment

Open PowerShell in the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Open `.env`:

```powershell
notepad .env
```

Replace the placeholder `SECRET_KEY` with a randomly generated value. Generate one using:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Keep `.env` private and do not commit it to GitHub. The application can generate a temporary random key if one is omitted, but sessions and CSRF tokens will reset when the server restarts.

### 4. Add the dataset

Place the downloaded `T1.csv` file in:

`data/raw/T1.csv`

The CSV is excluded from this repository because its redistribution permission has not been established.

## Account Database and First Use

Run the application:

```powershell
python app.py
```

The application automatically initializes an empty SQLite account database at `data/accounts.sqlite3` using `db.create_all()`. No account is seeded.

Open the application and visit `/auth/signup` to create an evaluation account. Sign in at `/auth/signin` afterward.

All state-changing forms include CSRF tokens. Signing out uses a POST form rather than a GET link.

## Running and Regenerating Analysis

Start the application:

```powershell
python app.py
```

Open [http://127.0.0.1:5000/](http://127.0.0.1:5000/) and sign in.

Use **Run Analysis** to regenerate the filtered result set. The pipeline rereads `data/raw/T1.csv`, standardizes the data in memory, reports cleaning decisions, derives power deviation, computes statistical summaries, and renders the current charts and animations.

The original CSV is never overwritten.

### Available Downloads

- Static graphs in PNG and PDF formats.
- Self-contained HTML animations with Play/Pause controls.
- Processed CSV export.

The dashboard uses Plotly.js from its CDN for embedded charts. Downloaded animation HTML files include Plotly so they can be opened offline.

## Statistical Methods

The application uses the following methods:

- Descriptive statistics: count, mean, median, standard deviation, and variance.
- Distribution analysis: skewness and data spread.
- Outlier assessment: Interquartile Range (IQR).
- Relationship analysis: correlation.
- Group comparison: quarterly time-period analysis.
- Power deviation analysis: comparison of actual and theoretical power values.

## Tests

Run the automated test suite:

```powershell
python -m pytest -q
```

The test suite covers registration, duplicate accounts, email and password validation, login success and failure, CSRF rejection, POST logout, logout confirmation, protected routes, analysis API, filters, CSV export, PNG/PDF downloads, animation downloads, and dataset calculations.

## Limitations

- The dataset represents one turbine measurement stream; it cannot support multi-turbine comparisons.
- The source does not provide a turbine ID column.
- The original theoretical power column is labeled `KWh`; its unit interpretation should be verified before making direct comparisons with actual power in kW.
- Missing timestamps and invalid observations may affect the analysis. The application reports its cleaning decisions rather than inventing replacement observations.
- The findings describe the available dataset and should not be treated as a certified turbine performance assessment.
- The raw dataset is not included in this repository because its redistribution permission has not been established.

## Project Structure

```text
WINDMETRICS/
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── app/
│   ├── __init__.py
│   ├── auth.py
│   ├── extensions.py
│   ├── forms.py
│   ├── models.py
│   ├── routes.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── analysis.py
│   │   ├── database.py
│   │   ├── pipeline.py
│   │   └── visualizations.py
│   ├── static/
│   │   ├── css/styles.css
│   │   └── js/dashboard.js
│   └── templates/
│       ├── auth/
│       ├── base.html
│       ├── dashboard.html
│       ├── error.html
│       ├── methodology.html
│       └── results.html
├── data/
│   └── raw/
│       └── T1.csv  (obtained separately; not committed)
└── tests/
    └── test_app.py
```

## Author

**CYRUS JUSTINE BARRIENTOS**  
TUPM-26-4184  
Computer Programming 1  
Research Topic: REN-01 – Renewable Energy Systems