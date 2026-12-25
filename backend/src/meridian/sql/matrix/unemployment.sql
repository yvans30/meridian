with series as materialized (
  select l.period_start, l.period_end, l.value from known_values(%(today)s) l
  join assets a on a.id = l.asset_id join metrics m on m.id = l.metric_id
  where a.ticker = 'US_UNEMPLOYMENT' and m.code = 'UNEMPLOYMENT'
)
select p.period_start, coalesce(last.value, known.value), to_char(known.period_end, 'YYYY-MM'), known.published_on,
       known.published_on between p.period_start and p.period_end
from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s) p
left join lateral (
  select value from series where %(granularity)s not in ('day', 'week')
    and period_end between p.period_start and p.period_end
  order by period_end desc limit 1
) last on true
left join lateral (
  select * from macro_latest_known('US_UNEMPLOYMENT', 'UNEMPLOYMENT', least(p.period_end, %(today)s::date))
  where %(granularity)s in ('day', 'week')
) known on true
order by p.period_start;
