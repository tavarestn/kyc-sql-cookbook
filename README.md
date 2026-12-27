# KYC SQL Cookbook

![tests](https://github.com/tavarestn/kyc-sql-cookbook/actions/workflows/ci.yml/badge.svg)
![sql](https://img.shields.io/badge/SQL-DuckDB-yellow)
![python](https://img.shields.io/badge/python-3.12-blue)
![license](https://img.shields.io/badge/license-MIT-green)

**Nine AML and KYC detection patterns written as plain, commented SQL, each one tested against synthetic
bank data with known suspicious cases planted in it.**

Most transaction monitoring starts as a SQL query someone wrote and nobody can explain a year later. This
cookbook keeps each rule small, readable and explainable: every alert says why it fired, in words an
analyst or an auditor can check.

> All data is **synthetic** and fictional, including the watchlist (ids start with `FIC-`). Personal
> project, not affiliated with any employer.

## The patterns

| # | Pattern | What it looks for | Rule |
|---|---|---|---|
| 01 | [Structuring](sql/01_structuring.sql) | Cash split to stay under a reporting threshold | 3+ cash deposits of R$9,000 to R$9,999.99 within 3 days |
| 02 | [Pass-through](sql/02_pass_through.sql) | Mule accounts moving money on quickly | R$10,000+ in, 80%+ out within 24 hours |
| 03 | [Velocity spike](sql/03_velocity_spike.sql) | An account emptied in a day | Daily outflow R$10,000+ and 10x the prior 30-day average |
| 04 | [Shared identifiers](sql/04_shared_identifiers.sql) | Mule rings and synthetic identities | 3+ customers on one phone number |
| 05 | [Dormant reactivation](sql/05_dormant_reactivation.sql) | Bought or taken-over quiet accounts | R$10,000+ in after 30+ days of no activity |
| 06 | [Round amounts](sql/06_round_amounts.sql) | Layering with made-up values | 5+ transfers of exact round thousands within 7 days |
| 07 | [High-risk corridor](sql/07_high_risk_corridor.sql) | Payments to FATF "call for action" countries | R$5,000+ sent to a listed country |
| 08 | [Watchlist screening](sql/08_watchlist_screening.sql) | Names close to a sanctioned name | Jaro-Winkler 0.92+ after normalising and sorting words |
| 09 | [KYC review overdue](sql/09_kyc_review_overdue.sql) | Late periodic reviews | High risk 12 months, medium 24, low 36 |

## Results

On the synthetic dataset (300 customers, 60 days, seed 42), every pattern catches every planted case and
flags no background customer. Full table: [docs/RESULTS.md](docs/RESULTS.md).

| Pattern | Alerts | Planted cases caught |
|---|---|---|
| Structuring | 3 | 3 of 3 |
| Pass-through | 3 | 3 of 3 |
| Velocity spike | 7 | 3 of 3 (+3 pass-through, +1 high-risk corridor) |
| Shared identifiers | 5 | 5 of 5 |
| Dormant reactivation | 2 | 2 of 2 |
| Round amounts | 2 | 2 of 2 |
| High-risk corridor | 2 | 2 of 2 |
| Watchlist screening | 3 | 3 of 3 |
| KYC review overdue | 3 | 3 of 3 |

The overlaps are deliberate. A mule that moves R$30,000 in a day is also a velocity spike, and real
monitoring sees the same: one customer, several alerts, which is why alerts are grouped into cases.

The scores are perfect because the cases are planted. The point of measuring them is the opposite case:
if a change to a query stops catching what it should, or starts flagging normal customers, the tests fail.

## Example

Each query returns one row per alert with its evidence:

```sql
-- 08_watchlist_screening.sql (excerpt)
select
    c.customer_id,
    c.full_name,
    w.listed_name,
    round(jaro_winkler_similarity(c.key, w.key), 3) as similarity
from norm_customers c
cross join norm_list w
where jaro_winkler_similarity(c.key, w.key) >= 0.92
```

| full_name | listed_name | similarity |
|---|---|---|
| DRAZENKO, Viktor | Viktor Drazenko | 1.000 |
| Amira Qadoury | Amira Qadouri | 0.969 |
| Lev  Ostrakov | Lev Ostrakhov | 0.985 |

Word order, spelling variants and extra spaces all match. A screening hit is never a decision: the evidence
column says so, and a human confirms it.

## Quick start

```bash
git clone https://github.com/tavarestn/kyc-sql-cookbook.git
cd kyc-sql-cookbook
pip install -r requirements.txt

PYTHONPATH=src python -m cookbook.run   # runs all nine patterns, writes docs/RESULTS.md
pytest -q                                # 21 tests
```

To use a pattern on your own data, load tables named `customers`, `transactions`, `watchlist` and
`high_risk_countries` with the columns in [src/cookbook/generate.py](src/cookbook/generate.py), then run the
`.sql` file. The SQL is standard enough to port to Snowflake, Databricks or BigQuery with small changes
(`jaro_winkler_similarity` has an equivalent in each).

## How the test data works

[src/cookbook/generate.py](src/cookbook/generate.py) builds normal activity that never trips a rule on its
own (amounts carry cents, stay under R$3,000 and go to low-risk countries), then plants known cases and
records them in a `truth` table. The tests check, for every pattern, that all planted cases are caught and
that no background customer is flagged.

## Limitations

* Thresholds are illustrative, not regulatory. Real values depend on the institution's risk assessment.
* Rules this simple are a starting point. Production monitoring adds customer segments, peer groups and
  tuning based on analyst outcomes.

## Related

* [fincrime-data-platform](https://github.com/tavarestn/fincrime-data-platform): the daily pipeline these rules would run on
* [sanctions-screening-agent](https://github.com/tavarestn/sanctions-screening-agent): name screening measured on the real OFAC list
* [aml-transaction-monitoring](https://github.com/tavarestn/aml-transaction-monitoring): AML rules measured with precision and recall
