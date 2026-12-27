-- Structuring (smurfing): several cash deposits just under a reporting threshold.
-- Why it matters: splitting cash to stay below R$10,000 avoids automatic reporting.
-- Rule: 3+ cash deposits between R$9,000 and R$9,999.99 by one customer within 3 days.
with deposits as (
    select customer_id, txn_ts, amount
    from transactions
    where txn_type = 'cash_deposit' and amount between 9000 and 9999.99
),
windows as (
    select
        a.customer_id,
        a.txn_ts as window_start,
        count(*) as deposits,
        sum(b.amount) as total
    from deposits a
    join deposits b
      on b.customer_id = a.customer_id
     and b.txn_ts between a.txn_ts and a.txn_ts + interval 3 day
    group by a.customer_id, a.txn_ts
)
select
    'STRUCTURING' as rule,
    customer_id,
    max(deposits) as deposits,
    max(total) as total_brl,
    max(deposits) || ' cash deposits just under R$10,000 within 3 days' as evidence
from windows
where deposits >= 3
group by customer_id
