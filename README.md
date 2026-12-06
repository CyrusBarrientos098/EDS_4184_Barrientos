# WINDMETRICS

WINDMETRICS is a Flask research dashboard for **Statistical Analysis of Wind Turbine Power Curve Deviation Using SCADA Data**.

**Student:** CYRUS JUSTINE BARRIENTOS  
**Student ID:** TUPM-26-4184  
**Research topic ID:** REN-01

## Implemented requirements

- Animated Sign Up, Sign In, and signed-out confirmation pages.
- Flask-Login session authentication, Flask-SQLAlchemy, SQLite, and Flask-WTF CSRF protection.
- Email validation, password confirmation, duplicate-account prevention, and Werkzeug password hashing.
- Protected dashboard, results, methodology, analysis API, CSV export, static graph downloads, and animation downloads.
- Separate pipeline functions for loading, standardization, cleaning, filtering, analysis, visualization, and export.
- NumPy mean, median, sample standard deviation, variance, skewness, correlation, and IQR outlier assessment.
- Quarterly time-period comparison, justified by the complete January–December 2018 coverage.
- Cleaning summary with missing values, duplicates, invalid values, removed rows, and final row count.
- Five existing Plotly visualizations preserved and displayed inside the protected dashboard.
- Two playable Plotly animations with Play/Pause controls and self-contained HTML downloads.
- Matplotlib PNG/PDF downloads for static graphs.
- Existing date/wind-speed filtering, Results & Discussion page, Methodology page, CSV export, and raw-data handling preserved.

The approved source remains only `data/raw/T1.csv`. It has no turbine ID column, so this project represents one turbine measurement stream and does not invent multiple-turbine comparisons.

## Setup

PowerShell:

```powershell
& "C:\Path\To\python.exe" -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and replace `SECRET_KEY` with a random value. Generate one with:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

The application reads the secret from environment configuration. If it is omitted for a quick local evaluation, a temporary random key is generated for that process; sessions and CSRF tokens will reset when the server restarts.

## Account database and first use

Run the application once:

```powershell
python app.py
```

The application factory automatically initializes an empty SQLite account database at `data/accounts.sqlite3` using `db.create_all()`. No account is seeded. Visit `/auth/signup` to create the evaluation account, then sign in at `/auth/signin`.

All state-changing forms include CSRF tokens. Sign out is intentionally a POST form, not a GET link.

## Run and regenerate analysis

```powershell
python app.py
```

Open http://127.0.0.1:5000/ and sign in. Use **Run analysis** to regenerate the filtered result set. The pipeline always rereads `data/raw/T1.csv`, standardizes it in memory, reports cleaning decisions, derives power deviation, computes NumPy statistics, and renders the current charts and animations. The raw CSV is never overwritten.

Protected output links are available on the dashboard:

- PNG/PDF static graphs
- Self-contained HTML animations with Play/Pause controls
- Processed CSV export

The browser dashboard uses Plotly.js from its CDN for its embedded charts. Downloaded animation HTML files include Plotly so they can be opened offline.

## Tests

```powershell
python -m pytest -q
```

The test suite covers registration, duplicate accounts, email/password validation, password login failure/success, CSRF rejection, POST logout, logout confirmation, protected routes, analysis API, filters, CSV export, PNG/PDF downloads, animation downloads, and real dataset calculations.

## Project structure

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
│   │   ├── analysis.py
│   │   ├── database.py
│   │   ├── pipeline.py
│   │   └── visualizations.py
│   ├── static/
│   │   ├── css/styles.css
│   │   └── js/dashboard.js
│   └── templates/
│       ├── auth/
│       │   ├── logout_confirmation.html
│       │   ├── signin.html
│       │   └── signup.html
│       ├── base.html
│       ├── dashboard.html
│       ├── error.html
│       ├── methodology.html
│       └── results.html
├── data/
│   └── raw/T1.csv
└── tests/
    └── test_app.py
```

The Computer Programming 1 guideline attachment was not available as a file in the inspected workspace. The implementation audit therefore followed the requirements supplied in the project request.
