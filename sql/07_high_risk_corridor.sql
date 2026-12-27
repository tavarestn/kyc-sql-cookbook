-- High-risk corridor: money sent to a high-risk jurisdiction.
-- Why it matters: FATF "call for action" countries need enhanced due diligence on every payment.
-- Rule: an outgoing transfer of R$5,000+ to a country on the high-risk list.
select
    'HIGH_RISK_CORRIDOR' as rule,
    t.customer_id,
    t.txn_ts,
    t.amount as amount_brl,
    t.counterparty_country,
    'R$' || t.amount || ' sent to ' || t.counterparty_country as evidence
from transactions t
join high_risk_countries h on h.country_code = t.counterparty_country
where t.txn_type in ('transfer_out', 'pix_out')
  and t.amount >= 5000
