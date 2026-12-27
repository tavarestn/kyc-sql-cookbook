-- Watchlist screening: customer names that look like a sanctioned name.
-- Why it matters: exact matching misses typos, spelling variants and "SURNAME, First" formats.
-- Rule: Jaro-Winkler similarity of 0.92+ after lowercasing, removing punctuation and sorting words.
with norm_customers as (
    select customer_id, full_name,
           array_to_string(list_sort(list_filter(
               string_split(regexp_replace(lower(full_name), '[^a-z ]', '', 'g'), ' '), lambda x: x <> '')), ' ') as key
    from customers
),
norm_list as (
    select list_id, listed_name,
           array_to_string(list_sort(string_split(lower(listed_name), ' ')), ' ') as key
    from watchlist
)
select
    'WATCHLIST_MATCH' as rule,
    c.customer_id,
    c.full_name,
    w.list_id,
    w.listed_name,
    round(jaro_winkler_similarity(c.key, w.key), 3) as similarity,
    '"' || c.full_name || '" looks like listed name "' || w.listed_name || '" (' ||
        round(jaro_winkler_similarity(c.key, w.key), 3) || '). A human must confirm.' as evidence
from norm_customers c
cross join norm_list w
where jaro_winkler_similarity(c.key, w.key) >= 0.92
