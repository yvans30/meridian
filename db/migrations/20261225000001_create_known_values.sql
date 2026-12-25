-- migrate:up
create function known_values(p_on date)
returns table (asset_id int, metric_id int, period_start date, period_end date, value numeric) language sql stable as $$
  select distinct on (o.asset_id, o.metric_id, o.id) o.asset_id, o.metric_id, o.period_start, o.period_end, v.value
  from observations o join observation_vintages v on v.observation_id = o.id
  where (v.published_at at time zone 'UTC')::date <= p_on
  order by o.asset_id, o.metric_id, o.id, v.published_at desc, v.revision_number desc
$$;

-- migrate:down
drop function known_values(date);
