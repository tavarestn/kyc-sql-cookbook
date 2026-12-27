-- Round amounts: many transfers of exact round values.
-- Why it matters: real payments rarely end in 000; repeated round transfers suggest layering.
-- Rule: 5+ outgoing transfers that are exact multiples of R$1,000 (R$5,000 or more) within 7 days.
with round_txn as (
    select customer_id, txn_ts, amount
    from transactions
    where txn_type in ('transfer_out', 'pix_out')
      and amount >= 5000
      and amount % 1000 = 0
)
select
    'ROUND_AMOUNTS' as rule,
    a.customer_id,
    count(*) as round_transfers,
    sum(b.amount) as total_brl,
    count(*) || ' transfers of exact round thousands within 7 days' as evidence
from round_txn a
join round_txn b
  on b.customer_id = a.customer_id
 and b.txn_ts between a.txn_ts and a.txn_ts + interval 7 day
group by a.customer_id, a.txn_ts
having count(*) >= 5
qualify row_number() over (partition by a.customer_id order by count(*) desc) = 1
