with inserted as (
  insert into observations (asset_id, metric_id, source_id, period_start, period_end)
  values (%(asset_id)s, %(metric_id)s, %(source_id)s, %(period_start)s::date, %(period_end)s)
  on conflict do nothing
  returning id, asset_id, metric_id, source_id, period_start, period_end
)
select * from inserted
union all
select id, asset_id, metric_id, source_id, period_start, period_end from observations
where asset_id = %(asset_id)s and metric_id = %(metric_id)s and source_id = %(source_id)s
  and period_start is not distinct from %(period_start)s::date and period_end = %(period_end)s
limit 1;
