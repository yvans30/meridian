-- migrate:up
create aggregate product(numeric) (sfunc = numeric_mul, stype = numeric, initcond = '1');

create function adjusted_prices(p_today date)
returns table (asset_id int, trade_date date, close numeric, volume numeric) language sql stable as $$
  select p.asset_id, p.trade_date, p.close / s.factor, p.volume * s.factor
  from prices p
  cross join lateral (
    select product(c.ratio) as factor from corporate_actions c
    where c.asset_id = p.asset_id and c.action_type = 'split' and c.ex_date > p.trade_date and c.ex_date <= p_today
  ) s
$$;

create function latest_values()
returns table (asset_id int, metric_id int, period_start date, period_end date, value numeric) language sql stable as $$
  select distinct on (o.asset_id, o.metric_id, o.id) o.asset_id, o.metric_id, o.period_start, o.period_end, v.value
  from observations o join observation_vintages v on v.observation_id = o.id
  order by o.asset_id, o.metric_id, o.id, v.published_at desc, v.revision_number desc
$$;

create function matrix_periods(p_asset_id int, p_granularity text, p_count int, p_until date, p_today date)
returns table (period_start date, period_end date, partial boolean) language sql stable as $$
  with history as (
    select min(trade_date) as first_session, max(trade_date) as last_session from prices where asset_id = p_asset_id
  ), shown as (
    select distinct date_trunc(p_granularity, trade_date::timestamp)::date as starts from prices
    where asset_id = p_asset_id and (p_until is null or trade_date <= p_until)
    order by starts desc limit p_count
  ), bounded as (
    select starts, (starts + case p_granularity when 'quarter' then interval '3 months'
                                                else ('1 ' || p_granularity)::interval end)::date - 1 as ends
    from shown
  )
  select starts, ends,
    ends >= p_today
    or h.first_session between starts and ends
    -- No later session and the last weekday of the period is missing: prices were not refreshed.
    or h.last_session < ends - greatest(extract(isodow from ends)::int - 5, 0)
  from bounded cross join history h
  order by starts
$$;

-- migrate:down
drop function matrix_periods(int, text, int, date, date);
drop function latest_values();
drop function adjusted_prices(date);
drop aggregate product(numeric);
