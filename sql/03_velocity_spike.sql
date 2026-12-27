-- Velocity spike: one day of outflow far above the customer's own normal.
-- Why it matters: account takeover and scams often empty an account in a single day.
-- Rule: daily outflow of R$10,000+ and at least 10x the average of the previous 30 days.
with daily as (
    select customer_id, cast(txn_ts as date) as day, sum(amount) as outflow
    from transactions
    where txn_type in ('pix_out', 'transfer_out', 'card')
    group by 1, 2
),
with_baseline as (
    select
        d.*,
        (select coalesce(sum(p.outflow), 0) / 30.0
           from daily p
          where p.customer_id = d.customer_id
            and p.day between d.day - 30 and d.day - 1) as avg_prior_30d
    from daily d
)
select
    'VELOCITY_SPIKE' as rule,
    customer_id,
    day,
    outflow as outflow_brl,
    round(avg_prior_30d, 2) as avg_daily_prior_30d,
    'Outflow of R$' || outflow || ' vs R$' || round(avg_prior_30d, 2) || ' a day in the previous 30 days' as evidence
from with_baseline
where outflow >= 10000
  and outflow >= 10 * avg_prior_30d
