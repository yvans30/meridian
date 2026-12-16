select p.period_start, last.close
from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s) p
cross join lateral (
  select close from adjusted_prices(%(today)s)
  where asset_id = %(asset_id)s and trade_date between p.period_start and p.period_end
  order by trade_date desc limit 1
) last
order by p.period_start;
