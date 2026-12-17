# Hotel Occupancy and Pricing Analysis Using Big Data Analytics

**Group members:** Krishna, Srinivas, Lokesh


## Dashboard
- Hotel type, market segment and arrival-date filters apply to every KPI and chart.
- Booking demand and non-canceled booked room nights by month and hotel.
- Cancellation rate by hotel, booking status, lead-time band and market segment.
- Estimated room revenue and weighted realized ADR.
- Data-dependent pricing recommendations to test, not claims of optimal pricing.
- Downloadable filtered summary CSV files and data-quality counts.

## Dataset
Download [Hotel Booking Demand](https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand)
and extract `hotel_bookings.csv`. The app accepts the original dataset's column names.
Place the CSV in `data/hotel_bookings.csv` or upload it through the app.
Use authorized public data only. No raw dataset is included; it is ignored by Git by default.
Do not publish guest identifiers or any data you are not authorized to redistribute.

## Run locally on Windows (PowerShell)
Install Python 3.11 or 3.12 and Git first. Open PowerShell in the extracted project folder.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL printed by Streamlit (normally http://localhost:8501).
Upload the CSV using the sidebar. All charts update as filters change.
If Python 3.12 is not installed, use `python -m venv .venv` with a supported version.

macOS/Linux: use `python3 -m venv .venv`, then
`.venv/bin/python -m pip install -r requirements.txt` and
`.venv/bin/python -m streamlit run app.py`.

## Batch analytics and optional Spark/Parquet

The dashboard uses pandas to avoid a Java/Spark dependency on the web host.
The batch script uses the same cleaning and formulas and can export either pandas
summaries or optional Spark SQL summaries with a Parquet dataset.

```powershell
.\.venv\Scripts\python.exe data_analysis.py --input data/hotel_bookings.csv
```

For the optional local Spark pipeline, install Java 17 and configure JAVA_HOME,
then run:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-spark.txt
.\.venv\Scripts\python.exe data_analysis.py --input data/hotel_bookings.csv --spark
```

Output folder: results/ with overview, monthly, hotel_summary, lead_time and
segment CSV files, data_quality.json, and (when using Spark) bookings.parquet.
Spark processes the selected clean fields; it is run in local mode, not a distributed
cluster. No performance benefit is asserted without measurement.

## Push to GitHub

Create an empty repository at https://github.com/new named
Hotel-Occupancy-Pricing-Analytics (do not initialize it with README).
Open PowerShell in the project folder, replace YOUR_USERNAME with your GitHub
username, and run:

```powershell
git init -b main
git add .
git status
git commit -m "Add hotel analytics dashboard and Python pipeline"
git remote add origin https://github.com/YOUR_USERNAME/Hotel-Occupancy-Pricing-Analytics.git
git push -u origin main
```

Git may ask you to authenticate or set your commit name/email. Check git status
before committing; the dataset, generated results, local environment and credentials
must not be unintentionally published. The existing documents in documentation/
are previous drafts; review them before pushing publicly. If you already created
a repository with commits, clone it first and copy the project files into that clone.

## Deploy on Streamlit Community Cloud

1. Sign in at https://share.streamlit.io/ and connect GitHub.
2. Create an app and select your repository, the main branch and app.py as the entrypoint.
3. Deploy. Share the generated app URL with your professor.
4. The application will initially prompt for the input CSV unless a permitted dataset
   has been added at data/hotel_bookings.csv. The uploader supports a professor-run demo.
   If authorized to redistribute the public CSV, you may explicitly commit it using
   git add -f data/hotel_bookings.csv, then commit and push. Do not do this with private data.

Official guide: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

## Measures and interpretation
| Measure | Formula |
|---|---|
| Demand | Number of booking records |
| Cancellation rate | Canceled / all bookings × 100 |
| Occupancy proxy | Non-canceled booked nights = (weekday + weekend nights) × (1 − cancellation flag) |
| Estimated revenue | Sum of ADR × non-canceled booked nights |
| Estimated realized ADR | Total estimated revenue / total non-canceled booked nights |

Actual occupancy percentage requires available room nights, which the dataset does not
supply. Room nights and revenue are allocated to arrival month rather than individual
stay dates. Estimated revenue is not verified payment data. Currency units are inherited
from the supplied ADR field. The analysis is descriptive, not a demand forecast or a
causal pricing model. Partial months and small segments can distort comparisons.

## Testing
Run `python -m unittest discover -s tests -v`. Synthetic fixtures used by tests
are not hotel data or submission findings. App smoke tests check the empty state,
loading and filtering a tiny synthetic dataset, and empty filter selections.
Real dataset analysis and optional Spark execution still require verification.

## Group contribution 
- Krishna: dataset preparation and Python cleaning.
- Srinivas: metric calculation, Spark SQL and business analysis.
- Lokesh: dashboard, GitHub repository and presentation.



