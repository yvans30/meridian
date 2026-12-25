with series as (
  select l.period_end, l.value from known_values(%(today)s) l
  join assets a on a.id = l.asset_id join metrics m on m.id = l.metric_id
  where a.ticker = %(series)s and m.code = %(metric)s
)
select
  (select value from series where period_end < %(start)s order by period_end desc limit 1),
  (select value from series where period_end between %(start)s and %(end)s order by period_end desc limit 1);
