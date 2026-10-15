-- migrate:up
create view v_observations as
select o.asset_id, o.metric_id, o.source_id, o.period_start, o.period_end, v.value, v.published_at,
       v.published_at_source, v.revision_number
from observations o join observation_vintages v on v.observation_id = o.id
union all
select p.asset_id, m.id, p.source_id, null::date, p.trade_date, p.close,
       (p.trade_date + 1)::timestamp at time zone 'UTC', 'source', 0::smallint
from prices p join metrics m on m.code = 'PRICE_CLOSE'
union all
select p.asset_id, m.id, p.source_id, null::date, p.trade_date, p.volume,
       (p.trade_date + 1)::timestamp at time zone 'UTC', 'source', 0::smallint
from prices p join metrics m on m.code = 'VOLUME' where p.volume is not null;

-- migrate:down
drop view v_observations;
