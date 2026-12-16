with prices as (
  select asset_id, trade_date, close from adjusted_prices(%(today)s)
  where asset_id in (%(asset_id)s, %(benchmark_id)s)
), last as (
  select trade_date, close from prices
  where asset_id = %(asset_id)s and trade_date between %(start)s and %(end)s order by trade_date desc limit 1
), before as (
  select trade_date, close from prices
  where asset_id = %(asset_id)s and trade_date < %(start)s order by trade_date desc limit 1
)
select (last.close / before.close - 1) * 100, (bench_last.close / bench_before.close - 1) * 100,
  period_is_partial(%(asset_id)s, %(start)s, %(end)s, %(today)s)
from last
left join before on true
left join prices bench_last
  on bench_last.asset_id = %(benchmark_id)s and bench_last.trade_date = last.trade_date and before.close is not null
left join prices bench_before
  on bench_before.asset_id = %(benchmark_id)s and bench_before.trade_date = before.trade_date;
