-- Shared identifiers: several customers using the same phone number.
-- Why it matters: mule rings and synthetic identities often reuse contact details.
-- Rule: 3+ customers sharing one phone number. The same query works for email, device or address.
select
    'SHARED_IDENTIFIER' as rule,
    c.customer_id,
    c.phone,
    g.customers_on_phone,
    g.customers_on_phone || ' customers share phone ' || c.phone as evidence
from customers c
join (
    select phone, count(*) as customers_on_phone
    from customers
    group by phone
    having count(*) >= 3
) g using (phone)
