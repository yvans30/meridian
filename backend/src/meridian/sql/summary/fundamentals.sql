with days(position, known_on) as (values (1, %(before)s::date), (2, %(after)s::date))
select
  (select value from fund_ttm(%(asset_id)s, 'REVENUE', d.known_on, %(today)s) limit 1) as revenue_ttm,
  (select value from fund_ttm(%(asset_id)s, 'NET_INCOME', d.known_on, %(today)s) limit 1) as net_income_ttm,
  (select i.value / r.value * 100
   from fund_ttm(%(asset_id)s, 'OPERATING_INCOME', d.known_on, %(today)s) i
   join fund_ttm(%(asset_id)s, 'REVENUE', d.known_on, %(today)s) r using (period_end)
   where r.value <> 0) as operating_margin_ttm,
  (select o.value - k.value
   from fund_ttm(%(asset_id)s, 'OPERATING_CASH', d.known_on, %(today)s) o
   join fund_ttm(%(asset_id)s, 'CAPEX', d.known_on, %(today)s) k using (period_end)) as free_cash_flow_ttm
from days d
order by d.position;
