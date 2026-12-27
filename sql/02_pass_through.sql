-- Pass-through (money mule): a large amount comes in and most of it leaves quickly.
-- Why it matters: mule accounts are used to move fraud proceeds before anyone reacts.
-- Rule: an inbound transfer of R$10,000+ with 80%+ of it sent out within 24 hours.
with inbound as (
    select customer_id, txn_ts, amount
    from transactions
    where txn_type in ('transfer_in', 'pix_in') and amount >= 10000
)
select
    'PASS_THROUGH' as rule,
    i.customer_id,
    i.amount as received_brl,
    sum(o.amount) as sent_out_brl,
    'Received R$' || i.amount || ', sent out R$' || sum(o.amount) || ' within 24 hours' as evidence
from inbound i
join transactions o
  on o.customer_id = i.customer_id
 and o.txn_type in ('pix_out', 'transfer_out')
 and o.txn_ts between i.txn_ts and i.txn_ts + interval 24 hour
group by i.customer_id, i.txn_ts, i.amount
having sum(o.amount) >= 0.8 * i.amount
