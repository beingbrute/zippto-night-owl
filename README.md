# Zippto Night Owl: are late-night orders making or losing money?

Solo entry for the AccioJob India AI Open challenge, Data Analyst (Gen AI) track, Round 2 (Build).

Author: Aditya Ranjan

## Links

- Live dashboard: https://zippto-night-owl-aditya-ranjan.streamlit.app/
- Report (12 pages, includes the one-page CFO memo and the answer to each of the 12 questions): https://drive.google.com/file/d/1I1lstY5FwLCrbRX2jW6zWMvwUFYHuu-A/view?usp=sharing
- Repository: https://github.com/beingbrute/zippto-night-owl
- Dataset (from the organisers): https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip

The free Streamlit hosting puts the dashboard to sleep when nobody uses it. If you see a "wake up" button, click it and wait about a minute.

## Short answer

**Restore the ₹25 night fee.** Keep night delivery in Bengaluru and Mumbai. Test fewer overnight stores in Gurugram and Hyderabad after checking how much of the ₹2,300 nightly store cost can actually be avoided.

| Since launch, 28 Sep–22 Nov 2026 | Night | Day |
|---|---:|---:|
| Delivered orders | 29,343 | 144,383 |
| Contribution per order before night store costs | ₹48.71 | ₹97.17 |
| Night store cost per order | ₹70.23 | ₹0.00 |
| Contribution per order after store costs | **−₹21.52** | **+₹97.17** |

Night delivery lost **₹6.32 lakh** in eight weeks. Across 16 stores, each store averaged 32.75 orders a night. At the observed mix of fees, a store needed 48 whole orders to break even. Using the paid group's contribution of ₹61.99 per order gives a modelled threshold of 38. Demand may also fall when the fee returns.

Free delivery increased night orders per assigned user by 14.85% but reduced variable contribution per assigned user by ₹12.48 (95% CI for the change, −₹14.16 to −₹10.80). The experiment includes all 42,000 assigned customers, including those with zero night orders.

## Run the dashboard

From the repository root in PowerShell, create a virtual environment and install the dependencies. The dashboard uses the derived files already in the repository.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run dashboard/app.py
```

The default view covers all 16 weeks (316,981 delivered orders). Select weeks 9–16 for the launch period (173,726 orders). With all cities and groups selected, choose Night alone to reproduce 29,343 orders, −₹21.52 contribution per order and an 85.7% repeat rate (the tile shows one decimal). For daytime results, keep weeks 9–16 and select Morning, Afternoon and Evening together: 144,383 orders and +₹97.17.

## Reproduce the analysis

Download the organisers' dataset linked above. Extract these seven inputs directly into `data/` at the repository root. Both `data/` and `output/` are excluded from Git.

- `orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`
- `cost_sheet.json`, `cost_rider_by_hour.csv`, `experiment_assignment.csv`

After installing the dependencies above, stop Streamlit with Ctrl+C if it is running. Run the following commands in order. The SQL runner creates the answers used by the pandas check. Scripts 05 and 07 also regenerate dashboard files.

```powershell
python scripts/01_clean.py
python scripts/02_run_sql.py
python scripts/02_check_pandas.py
python scripts/03_experiment_stats.py
python scripts/04_experiment_margin.py
python scripts/05_build_dashboard_data.py
python scripts/06_night_users_day_orders.py
python scripts/07_night_forecast.py
python scripts/08_customer_intervals.py
python scripts/09_extra_checks.py
python -m pytest -q dashboard
```

| Script | What it does |
|---|---|
| `01_clean.py` | Cleans `orders.csv`, prints the before/after row count of every step, writes `output/orders_clean.csv`, `refunds_clean.csv` and `counts.json` |
| `02_run_sql.py` | Runs the setup files and every query in `sql/` on the cleaned data and saves the answers |
| `02_check_pandas.py` | Recomputes Q2 to Q9 in pandas and compares them with the SQL answers |
| `03_experiment_stats.py` | Experiment: balance checks, night orders per assigned user, lift and confidence interval |
| `04_experiment_margin.py` | Experiment: margin per assigned user with a confidence interval |
| `05_build_dashboard_data.py` | Builds `dashboard/orders_slim.csv.gz`, the order-level file the dashboard reads (margin already worked out per order) |
| `06_night_users_day_orders.py` | Bonus: do night buyers order more during the day, before and after launch? |
| `07_night_forecast.py` | Bonus: 4-week night order forecast with a backtest and a range |
| `08_customer_intervals.py` | Experiment intervals using customers as the unit (customers were the unit randomised) |
| `09_extra_checks.py` | Counts the rows whose night flag changes when UTC time rows are converted to IST, and the randomised daytime-orders effect with a confidence interval |

`sql/` holds the queries. `q01` to `q12` answer the 12 business questions, with the same numbers as the report. `00_setup.sql` and `01_margin_setup.sql` create the cleaned views the other queries use. A letter after a number (for example `q06a`) is a supporting query for that question. `q13` files are for the bonus on night users' daytime orders.

## Dashboard code

[Streamlit page](dashboard/app.py) · [KPI calculations](dashboard/kpis.py) · [Filters](dashboard/filters.py) · [Question parser](dashboard/ask.py)

The dashboard tests cover the KPI calculations, filters and question parser. Run them with `python -m pytest -q dashboard`.

## Key definitions

- Launch: 28 Sep 2026, 00:00 IST. Dataset weeks 9 to 16 are launch weeks 1 to 8.
- Night: IST hour 0 to 3. Other bands: Morning 4 to 11, Afternoon 12 to 17, Evening 18 to 23. Rows stored in UTC are converted to IST first.
- Net GMV equals GMV less refunds linked to the original delivery by removing the refund ID's `-R` suffix.
- Net revenue = 22% × (GMV − discount) + delivery fee.
- Variable contribution per order = net revenue − rider cost at the order’s IST hour − ₹7 packaging.
- Final contribution per order = variable contribution − allocated night store cost. Day orders have zero night store cost. The dashboard and the report call this number margin per order.
- Each enabled store incurs ₹2,300 every night, even with zero orders. All 896 store-nights (16 stores × 56 nights) had orders. The dashboard divides each store-night's cost among its own orders. Total night store cost was ₹2,060,800.
- Only delivered orders count (316,981 after cleaning; 173,726 since launch). The cleaning decisions and the row counts at each step are in the report.

## The ask-the-data chat: what it is and its limits

The chat uses keyword rules. Check the filters shown with each answer, as unfamiliar wording can be misread.

- It answers eight numbers: orders, GMV, net GMV, average order value, margin per order, total margin, repeat rate, on-time %.
- It can narrow by city, hour band (night, day, morning, afternoon, evening), week and experiment group (control or free delivery).
- It rejects recognised requests for rankings, breakdowns, comparisons and unsupported locations. Use the drill-down tab for city and store comparisons.
- It gives one number per question. Per-user and per-hour numbers are refused; the Experiment tab has per-user figures.
- It reads weeks in a row ("weeks 9 to 12", "weeks 9 and 10"). Separate weeks such as "weeks 9 and 12" are refused.
- A word that contains "night" is read as the night band. A single "order" on its own is not read as "orders".
- The sidebar filters do not apply to the chat tab.
- Repeat rate is computed inside the selection asked about.

## How AI was used

Any AI tool was allowed in this challenge. I used ChatGPT and Claude.

- ChatGPT supplied the initial implementation package, code examples and independent checks of my numbers. It also supplied `q01_delivered_orders.sql`, `q10_duplicate_rows.sql`, `q11_utc_rows.sql` and `scripts/08_customer_intervals.py`; I ran them and checked their output against my own.
- Claude supplied skeletons, hints, scripts (including `09_extra_checks.py`), tests, explanations and report drafts.
- I developed and adapted the SQL queries, the dashboard's KPI and filter functions (`kpis.py`, `filters.py`) and the core logic of the ask-the-data parser from AI-provided skeletons, code examples and guidance. I ran the analysis locally, compared the SQL results with pandas, ran the tests, managed the repo, deployed the dashboard, reviewed the assumptions and wrote the business recommendation with AI assistance.

One early AI suggestion assumed refunds shared the original order ID. Claude identified the `-R` suffix. I ran the corrected cleaning script and confirmed that all 10,005 refund rows matched a delivery, with zero unmatched refunds. The report documents further checks on pages 11–12, and [AI_LOG.md](AI_LOG.md) lists the main places AI was wrong and how each was found.
