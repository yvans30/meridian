with series as (
  select l.period_start, l.period_end, l.value from known_values(%(today)s) l
  join assets a on a.id = l.asset_id join metrics m on m.id = l.metric_id
  where a.ticker = %(series)s and m.code = %(metric)s
), yearly as (
  select current.period_end, (current.value / past.value - 1) * 100 as value
  from series current
  left join series past on past.period_start = (current.period_start - interval '1 year')::date
)
select
  (select value from yearly where period_end < %(start)s order by period_end desc limit 1),
  (select value from yearly where period_end between %(start)s and %(end)s order by period_end desc limit 1);
