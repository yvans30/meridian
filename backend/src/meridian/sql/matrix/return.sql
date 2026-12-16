with prices as (
  select trade_date, close from adjusted_prices(%(today)s) where asset_id = %(asset_id)s
)
select p.period_start, (last.close / before.close - 1) * 100
from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s) p
cross join lateral (
  select close from prices where trade_date between p.period_start and p.period_end order by trade_date desc limit 1
) last
left join lateral (
  select close from prices where trade_date < p.period_start order by trade_date desc limit 1
) before on true
order by p.period_start;
