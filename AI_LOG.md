# Zippto Night Owl | AI use and verification

I used ChatGPT and Claude for this solo project. The [README](README.md) gives the commands to reproduce the analysis.

## Who contributed what

- **ChatGPT** supplied an initial implementation package, code examples, reviews of the report and dashboard, and three SQL files for Q1, Q10 and Q11. It also wrote [the customer-level interval script](scripts/08_customer_intervals.py).
- **Claude** supplied SQL and Python skeletons, code for the dashboard and analysis scripts, tests, explanations and report drafts. It also wrote [the extra checks](scripts/09_extra_checks.py).
- **I** developed and adapted queries, KPI calculations, filters and parts of the question parser using AI examples and guidance. I ran the analysis locally, reviewed the outputs, ran the tests, managed the repository and deployed the dashboard. I used the results to develop the recommendation with AI assistance.

## How I checked the results

- I ran the [SQL runner](scripts/02_run_sql.py). Q1 counts cleaned deliveries. Q10 and Q11 read the raw orders because cleaning removes duplicates and converts timestamps. The three results matched the cleaning log at 316,981 deliveries, 3,702 duplicates and 102,224 UTC rows.
- I ran the [pandas checks](scripts/02_check_pandas.py) to compare Q2–Q9 with the SQL results. Both methods use the same cleaned files, so this checks the calculations and cannot catch every cleaning error.
- I ran the dashboard tests with `python -m pytest -q dashboard`. All 63 passed. Live testing also exposed question wordings that earlier tests missed.
- I ran script 09 to verify two figures in the report. Converting UTC to IST changed the night flag on 17,710 raw rows. Free delivery increased the observed daytime average by 0.0326 orders per assigned user. The 95% interval (−0.0260 to +0.0912) includes zero, so the experiment provides no clear evidence of a daytime effect.

## Errors found and corrected

### Refund IDs

ChatGPT initially assumed that refunds shared their parent order ID. Claude identified the `-R` suffix. A direct join would miss the refunds and overstate net GMV. I ran the [corrected cleaning script](scripts/01_clean.py) and confirmed that all 10,005 refund rows matched a delivery after removing the suffix. No refunds were left unmatched.

### Forecast comparison

An initial comparison scored the moving averages on different sets of weeks. The [final backtest](scripts/07_night_forecast.py) compares all four averaging windows on the same 10 predictions. The first report draft also described every prediction as one week ahead. The code tests one to four weeks ahead, giving 4 + 3 + 2 + 1 predictions. Repeating the last week had the lowest mean absolute percentage error (1.27%) on this small, overlapping sample.

### Experiment uncertainty

Claude's initial intervals for average order value and contribution per order treated orders as independent. ChatGPT flagged that customers were randomised and could place multiple orders. Script 08 groups orders by customer and estimates uncertainty using customer-level totals. The estimated AOV difference was +₹0.99, with a 95% interval from −₹4.21 to +₹6.19.

### Dashboard and chat

Live checks revealed that the parser could return gross GMV for net GMV, ignore Delhi, misread a daytime request, and mishandle week 100. The parser and regression tests were updated (31 tests became 46). The chat still uses keyword rules, so the dashboard displays the filters it inferred. A headless run of 135 filter combinations found one crash in the dashboard page, which Claude wrote: with weeks 1 to 8 selected, the Experiment tab failed on an empty table. It now shows a message instead. The tests only cover cases someone thought of. A later ChatGPT audit rebuilt the repository and found three more wordings that returned a wrong number without saying so: "free-delivery" with a hyphen was read as no group, "weeks 9 and 10" was read as week 9 alone, and "night orders per user" returned total orders. Claude reproduced all three on the data. The parser now handles the hyphen, reads weeks in a row, refuses separate weeks and refuses per-user numbers, and 17 tests were added (63 in total).

The forecast tab also rounded the break-even threshold to 47 orders. At ₹48.71 per order, 47 orders contribute only ₹2,289.37 against ₹2,300 in store costs. The dashboard now rounds up to 48.

### Report accuracy

- The draft described all 3,702 duplicate pairs as cross-source. Of these, 1,547 were cross-source and 2,155 were within one source.
- Summing rounded city figures overstated the loss by one rupee at whole-rupee precision. The aggregate was −₹631,513.43, which rounds to −₹631,513.
- The fee-restoration scenario uses the paid group's observed ₹61.99 variable contribution per order. The resulting 38-order break-even threshold assumes that contribution holds after the fee returns. Demand could change.
