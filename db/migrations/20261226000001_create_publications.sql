-- migrate:up
-- The days a fundamental or macro value can change: read once, then each column takes the last one before its end.
create function fund_publications(p_asset_id int, p_codes text[])
returns table (published date) language sql stable as $$
  select distinct (v.published_at at time zone 'UTC')::date
  from observations o join metrics m on m.id = o.metric_id join observation_vintages v on v.observation_id = o.id
  where o.asset_id = p_asset_id and m.code = any (p_codes)
$$;

create function macro_publications(p_ticker text, p_code text)
returns table (published date) language sql stable as $$
  select distinct v.published_at::date
  from observations o join observation_vintages v on v.observation_id = o.id
  join assets a on a.id = o.asset_id join metrics m on m.id = o.metric_id
  where a.ticker = p_ticker and m.code = p_code
$$;

-- migrate:down
drop function macro_publications(text, text);
drop function fund_publications(int, text[]);
