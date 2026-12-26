with series as materialized (
  select l.period_start, l.period_end, l.value from known_values(%(today)s) l
  join assets a on a.id = l.asset_id join metrics m on m.id = l.metric_id
  where a.ticker = 'US_CPI_NSA' and m.code = 'CPI'
), pub as materialized (
  select published from macro_publications('US_CPI_NSA', 'CPI') where %(granularity)s in ('day', 'week')
), p as (
  select p.*, (select max(published) from pub where published <= least(p.period_end, %(today)s::date)) as known
  from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s) p
), known as (
  select d.known, l.* from (select distinct known from p where known is not null) d
  cross join lateral macro_latest_known('US_CPI_NSA', 'CPI', d.known) l
), base as (
  select k.known, b.value from known k
  join lateral macro_known('US_CPI_NSA', 'CPI', k.known) b
    on b.period_start = (k.period_start - interval '1 year')::date
)
select p.period_start, coalesce((last.value / before.value - 1) * 100, (known.value / base.value - 1) * 100),
       to_char(known.period_end, 'YYYY-MM'), known.published_on,
       known.published_on between p.period_start and p.period_end
from p
left join lateral (
  select period_start, value from series
  where %(granularity)s not in ('day', 'week')
    and period_end between p.period_start and p.period_end
  order by period_end desc limit 1
) last on true
left join series before
  on before.period_start = (last.period_start - interval '1 year')::date
left join known on known.known = p.known
left join base on base.known = p.known
order by p.period_start;
