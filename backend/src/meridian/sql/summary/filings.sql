-- A quarter that ended long before the range is a comparative restated in a later filing, not news of the range.
select fiscal_label(q.period_end, c.fiscal_year_end) as label, q.published_at,
  q.value as revenue,
  (select y.value from fund_yoy(%(asset_id)s, 'REVENUE', q.published_at, %(today)s) y
   where abs(y.period_end - q.period_end) <= 10) as revenue_change,
  (select n.value from fund_quarters(%(asset_id)s, 'NET_INCOME', q.published_at, %(today)s) n
   where abs(n.period_end - q.period_end) <= 10 order by n.published_at desc limit 1) as net_income,
  (select y.value from fund_yoy(%(asset_id)s, 'NET_INCOME', q.published_at, %(today)s) y
   where abs(y.period_end - q.period_end) <= 10) as net_income_change,
  (select e.value from fund_quarters(%(asset_id)s, 'EPS_DILUTED', q.published_at, %(today)s) e
   where abs(e.period_end - q.period_end) <= 10 order by e.published_at desc limit 1) as eps_diluted,
  (select y.value from fund_yoy(%(asset_id)s, 'EPS_DILUTED', q.published_at, %(today)s) y
   where abs(y.period_end - q.period_end) <= 10) as eps_diluted_change
from fund_quarters(%(asset_id)s, 'REVENUE', %(after)s, %(today)s) q
left join asset_fiscal_calendar c on c.asset_id = %(asset_id)s
where q.published_at between %(start)s and %(after)s and q.period_end > %(start)s::date - 200
order by q.published_at, q.period_end;
