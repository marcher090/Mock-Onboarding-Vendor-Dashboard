# GlobalBank | Vendor Onboarding Assessment

An interactive procurement dashboard built in Python, Streamlit, Plotly and SQLite. It reproduces the data and calculation logic of the earlier Power BI project, with a navy-and-teal report layout. All data is fictional. No API, external database, credentials or Power BI installation is needed.

## Run locally

Use Python 3.11 or 3.12. Extract this project and open a terminal in the folder containing `app.py`.

```bash
python -m venv .venv
```

Activate the environment: Windows PowerShell `.venv\Scripts\Activate.ps1`; macOS/Linux `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The app normally opens at `http://localhost:8501`. The database is bundled and resolved relative to the Python source, not the current working directory.

## Deploy from GitHub

GitHub stores the repository. Streamlit Community Cloud runs the Python server; GitHub Pages alone cannot execute this app.

1. Create a GitHub repository (for example `bank-vendor-onboarding`).
2. Add all files in this folder to its root, including `bank_vendor.db` and the hidden `.streamlit` and `.github` directories. Use Git to push the files, or upload them through GitHub.
3. Sign in at https://share.streamlit.io/ with GitHub, select **Create app**, and choose the repository, branch (usually `main`) and entry point `app.py`. Choose a supported Python version such as 3.11 or 3.12.
4. Deploy. Community Cloud installs the packages in `requirements.txt` automatically and serves the app on a `streamlit.app` URL.

Official instructions: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

Optional command-line publishing (replace the placeholder with your repository URL):

```bash
git init
git add .
git commit -m "Add SQL-backed vendor assessment dashboard"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/bank-vendor-onboarding.git
git push -u origin main
```

The SQLite file is approximately 12 MB, below GitHub's normal 100 MiB file limit. It is opened read-only; all sessions share the same synthetic data, while their filters and weights are independent. Do not put actual client records in a public repository.

## Report pages

- **Vendor Assessment:** focused executive KPIs, weighted ranking, monthly throughput, onboarding funnel, conditional-format KPI matrix, backlog and procurement recommendation.
- **Performance Simulation:** throughput, backlog, monthly SLA, overdue open cases, outcomes and a monthly drill-down.
- **Risk & Compliance:** mandatory gate assessments, risk KPIs and overdue trends.
- **Cost Analysis:** fixed and variable cost, unit economics and monthly spend.
- **Scenarios:** compare five predefined stress scenarios with the current settings; export results.
- **Weighted Scorecard:** six adjustable weights, normalized scoring, eligible vendor recommendation.
- **Model Assumptions:** source parameters, seasonal/ramp assumptions, targets and model limitations.

Global slicers: complexity (3 levels), 1,000–40,000 applications/month (500 steps), 70–130% staffing (10-point steps), 3/6/12-month horizon, 2/3/5/7-day SLA and seasonal/flat profile. Vendor focus switches the KPI cards and funnel and highlights comparison trends. All vendors remain visible for comparison. Plotly charts support hover, zoom and legend toggling. Export the current monthly records from any page. The Scenarios page supports multiple scenario comparisons and a separate CSV export.

## Repository structure

```text
app.py                       Streamlit UI and Plotly charts
data.py                      SQL queries, aggregation and ranking
bank_vendor.db               All mock data in a single SQLite database
requirements.txt             Runtime Python dependencies
.streamlit/config.toml        Theme and server configuration
scripts/import_pbip.py        Recreate SQLite from original Power BI ZIP
scripts/reproduce_simulation.py  Original queue algorithm (optional CSV regeneration)
tests/test_data.py            Data/model verification
tests/test_app.py             Streamlit AppTest smoke tests
.github/workflows/tests.yml   Automated tests on push / pull request
README.md                    Setup and data documentation
```

## SQLite model and provenance

The simulation table was decoded directly from the original Power BI semantic model's compressed Power Query CSV, not independently re-estimated. It contains **119,448 monthly rows**: 3,318 distinct demand/capacity profiles × 3 vendors × 12 months, with four SLA options stored as separate columns. All 18 original Power BI tables were migrated; identifier names were converted to lowercase snake_case. The database also includes supporting control assessments, default weights, scenario presets, assumptions, KPI targets and the prior default scenario verification results. The SHA-256 hash of the source simulation CSV is stored in `model_metadata`.

| Table | Grain / purpose |
| --- | --- |
| `simulation` | One vendor, complexity, volume, staffing, profile, month; composite primary key in that order except scenario fields precede vendor |
| `vendors` | One vendor; capacity, pricing, quality, qualitative scores, risk and gate |
| `months` | Month number and label |
| `complexity`, `demand`, `staffing`, `profile`, `horizon`, `sla` | Original permitted slicer values |
| `w_compliance`, `w_operations`, `w_technology`, `w_security`, `w_commercial`, `w_implementation` | Original permitted weight values |
| `stages`, `metrics`, `kpis` | Original Power BI report helper tables |
| `weights` | Dimension, label, default relative weight |
| `control_assessments` | Vendor × mandatory control assessment (from prior interactive mockup) |
| `complexity_assumptions`, `month_assumptions` | Workload, approval, seasonal and ramp parameters |
| `scenario_presets` | Five saved scenario configurations |
| `kpi_targets` | Green / amber KPI threshold values and direction |
| `model_metadata`, `default_scenario_check` | Provenance, constants and reference output |

Example SQL (works in DB Browser for SQLite or Python's sqlite3 module):

```sql
SELECT vendor, SUM(received) AS received, SUM(resolved) AS resolved,
       ROUND(100.0 * SUM(ontime3) / NULLIF(SUM(resolved), 0), 2) AS sla_pct,
       ROUND(1.0 * SUM(spend) / NULLIF(SUM(resolved), 0), 2) AS cost_per_case
FROM simulation
WHERE complexity = 'Complex' AND volume = 18000 AND staffing = 100
  AND demand_profile = 'Seasonal' AND monthno <= 12
GROUP BY vendor;
```

`data.py` uses the indexed scenario key to retrieve only 9, 18 or 36 rows per scenario (3 vendors × selected horizon). Values are bound SQL parameters. The SLA column suffix is whitelisted. Pandas aggregates those rows and calculates KPIs and scores; Streamlit caches scenario reads. Backlog and overdue counts use the final month, not sums. Rates are ratios of sums, not averages of monthly percentages. The three vendors represent alternatives and are never totaled together.

The data grid is precomputed; changing a slicer queries the matching deterministic simulation. No simulation process has to run during dashboard interaction. To change the underlying vendor assumptions or expand the supported grid, regenerate the corresponding simulation rows as well as reference tables. Editing a vendor's capacity field alone does not change historical precomputed throughput. `scripts/import_pbip.py` rebuilds a new database directly from the earlier ZIP if needed; it refuses to overwrite an existing file. The optional reproduction script generates the original simulation CSV for model development; it does not automatically update SQLite. No CSV is required for normal use.

## Default scenario verification

Complex, 18,000 applications/month, 100% staffing, seasonal profile, 12 months, 3-business-day SLA:

| Vendor | Resolved | Closing backlog | SLA attainment | Cost / resolved | Weighted score |
| --- | ---: | ---: | ---: | ---: | ---: |
| Meridian | 215,606 | 394 | 95.85% | $118.09 | 93.28 |
| Apex | 207,351 | 8,649 | 39.34% | $126.29 | 87.80 |
| Northstar | 188,354 | 27,646 | 5.31% | $135.25 | 80.13 |

These values match the prior Power BI project verification results, rather than the earlier static design illustration. Northstar's mandatory gates remain pending. A vendor with an eligible gate but SLA below 95% is flagged for remediation, not automatically excluded.

## Testing and limitations

```bash
python -m unittest discover -s tests -v
```

Five model tests passed in the authoring environment: SQLite integrity, full scenario coverage, row-level conservation/capacity/routing invariants, exact default KPI reconciliation, horizon and SLA selection, weight normalization, mandatory gates and stress cases. Python files compiled successfully. The Streamlit smoke test was skipped because Streamlit was not installed and package-network access was unavailable. The included GitHub Actions workflow installs dependencies and executes the runtime smoke test on push. The application has not been launched in a real Streamlit browser or deployed. Visual layout may vary by browser and Streamlit version.

The model is deterministic, not stochastic; no abandonment, rework, outages, holiday calendar or client response delays. The SLA denominator includes resolved cases only; open overdue cases are separately reported. Contract pricing is illustrative and excludes migration, inflation, tax and bank-retained oversight. This is a synthetic decision-support prototype, not a validated vendor assessment.
