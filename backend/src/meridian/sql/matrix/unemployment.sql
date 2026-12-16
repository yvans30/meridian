with series as materialized (
  select l.period_start, l.period_end, l.value from latest_values() l
  join assets a on a.id = l.asset_id join metrics m on m.id = l.metric_id
  where a.ticker = 'US_UNEMPLOYMENT' and m.code = 'UNEMPLOYMENT'
)
select p.period_start, last.value
from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s) p
left join lateral (
  select value from series where %(granularity)s not in ('day', 'week')
    and period_end between p.period_start and p.period_end
  order by period_end desc limit 1
) last on true
order by p.period_start;
