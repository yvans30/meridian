with series as materialized (
  select l.period_start, l.period_end, l.value from latest_values() l
  join assets a on a.id = l.asset_id join metrics m on m.id = l.metric_id
  where a.ticker = 'US_FED_FUNDS' and m.code = 'FED_FUNDS'
)
select p.period_start, avg(s.value)
from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s) p
left join series s on %(granularity)s not in ('day', 'week') and s.period_end between p.period_start and p.period_end
group by p.period_start
order by p.period_start;
