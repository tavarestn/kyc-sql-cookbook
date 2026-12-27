-- Dormant reactivation: a quiet account suddenly receives a large amount.
-- Why it matters: dormant accounts are bought or taken over to receive illicit funds.
-- Rule: an inbound amount of R$10,000+ after 30+ days with no transactions at all.
with ordered as (
    select
        *,
        lag(txn_ts) over (partition by customer_id order by txn_ts) as previous_ts,
        min(txn_ts) over () as data_start
    from transactions
)
select
    'DORMANT_REACTIVATION' as rule,
    customer_id,
    txn_ts,
    amount as amount_brl,
    'R$' || amount || ' received after ' ||
        date_diff('day', coalesce(previous_ts, data_start), txn_ts) || ' days without activity' as evidence
from ordered
where txn_type in ('transfer_in', 'pix_in')
  and amount >= 10000
  and date_diff('day', coalesce(previous_ts, data_start), txn_ts) >= 30
