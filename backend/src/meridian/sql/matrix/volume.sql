select p.period_start, sum(a.volume)
from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s) p
join adjusted_prices(%(today)s) a
  on a.asset_id = %(asset_id)s and a.trade_date between p.period_start and p.period_end
group by p.period_start
order by p.period_start;
