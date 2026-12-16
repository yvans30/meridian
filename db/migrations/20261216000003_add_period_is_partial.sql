-- migrate:up
create function period_is_partial(p_asset_id int, p_start date, p_end date, p_today date)
returns boolean language sql stable as $$
  select p_end >= p_today
    or min(trade_date) between p_start and p_end
    -- No later session and the last weekday of the period is missing: prices were not refreshed.
    or max(trade_date) < p_end - greatest(extract(isodow from p_end)::int - 5, 0)
  from prices where asset_id = p_asset_id
$$;

create or replace function matrix_periods(p_asset_id int, p_granularity text, p_count int, p_until date, p_today date)
returns table (period_start date, period_end date, partial boolean) language sql stable as $$
  with shown as (
    select distinct date_trunc(p_granularity, trade_date::timestamp)::date as starts from prices
    where asset_id = p_asset_id and (p_until is null or trade_date <= p_until)
    order by starts desc limit p_count
  ), bounded as (
    select starts, (starts + case p_granularity when 'quarter' then interval '3 months'
                                                else ('1 ' || p_granularity)::interval end)::date - 1 as ends
    from shown
  )
  select starts, ends, period_is_partial(p_asset_id, starts, ends, p_today) from bounded order by starts
$$;

-- migrate:down
create or replace function matrix_periods(p_asset_id int, p_granularity text, p_count int, p_until date, p_today date)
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
    or h.last_session < ends - greatest(extract(isodow from ends)::int - 5, 0)
  from bounded cross join history h
  order by starts
$$;
drop function period_is_partial(int, date, date, date);
