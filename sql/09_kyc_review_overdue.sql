-- KYC review overdue: periodic review is late for the customer's risk rating.
-- Why it matters: regulators expect high-risk customers to be reviewed more often.
-- Rule: high risk every 12 months, medium every 24 months, low every 36 months.
select
    'KYC_REVIEW_OVERDUE' as rule,
    customer_id,
    risk_rating,
    last_review_date,
    date_diff('day', last_review_date, as_of()) as days_since_review,
    risk_rating || '-risk customer last reviewed ' ||
        date_diff('day', last_review_date, as_of()) || ' days ago' as evidence
from customers
where date_diff('day', last_review_date, as_of()) >
      case risk_rating when 'high' then 365 when 'medium' then 730 else 1095 end
