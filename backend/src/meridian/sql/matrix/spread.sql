with prices as (
  select asset_id, trade_date, close from adjusted_prices(%(today)s)
  where asset_id in (%(asset_id)s, %(benchmark_id)s)
), asset as (
  select trade_date, close from prices where asset_id = %(asset_id)s
), benchmark as (
  select trade_date, close from prices where asset_id = %(benchmark_id)s
)
select p.period_start, (last.close / before.close - bench_last.close / bench_before.close) * 100
from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s) p
cross join lateral (
  select trade_date, close from asset where trade_date between p.period_start and p.period_end
  order by trade_date desc limit 1
) last
left join lateral (
  select trade_date, close from asset where trade_date < p.period_start order by trade_date desc limit 1
) before on true
left join benchmark bench_last on bench_last.trade_date = last.trade_date
left join benchmark bench_before on bench_before.trade_date = before.trade_date
order by p.period_start;
