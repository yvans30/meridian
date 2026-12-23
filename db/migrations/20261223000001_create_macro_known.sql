-- migrate:up
create function macro_known(p_ticker text, p_code text, p_on date)
returns table (period_start date, period_end date, value numeric, published_on date) language sql stable as $$
  select distinct on (o.id) o.period_start, o.period_end, v.value, v.published_at::date
  from observations o join observation_vintages v on v.observation_id = o.id
  join assets a on a.id = o.asset_id join metrics m on m.id = o.metric_id
  where a.ticker = p_ticker and m.code = p_code and v.published_at::date <= p_on
  order by o.id, v.published_at desc, v.revision_number desc
$$;

create function macro_latest_known(p_ticker text, p_code text, p_on date)
returns table (period_start date, period_end date, value numeric, published_on date) language sql stable as $$
  select * from macro_known(p_ticker, p_code, p_on) order by period_end desc limit 1
$$;

-- migrate:down
drop function macro_latest_known(text, text, date);
drop function macro_known(text, text, date);
