select latest.period_start, latest.period_end, latest.value, latest.published_at, latest.revision_number,
       latest.published_at_source = 'collected' as date_approximate
from (
  select distinct on (v.asset_id, v.metric_id, v.source_id, v.period_start, v.period_end) v.*
  from v_observations v
  join assets a on a.id = v.asset_id
  join metrics m on m.id = v.metric_id
  where a.ticker = %(ticker)s and m.code = %(metric_code)s
    and (v.published_at <= %(as_of)s or (%(soft)s and v.published_at_source = 'collected'))
  order by v.asset_id, v.metric_id, v.source_id, v.period_start, v.period_end,
           (v.published_at <= %(as_of)s) desc,
           case when v.published_at <= %(as_of)s then v.published_at end desc nulls last,
           v.published_at asc, v.revision_number desc
) latest
order by latest.period_end;
