-- migrate:up
create function fund_ttm(p_asset_id int, p_code text, p_as_of date, p_today date)
returns table (period_end date, value numeric, published_at date) language sql stable as $$
  with f as materialized (select * from fund_facts(p_asset_id, p_code, p_as_of, p_today)),
  annual as (
    select * from f where f.period_end - f.period_start between 350 and 380 order by f.period_end desc limit 1
  ),
  ytd as (
    select f.* from f, annual a
    where f.period_start between a.period_end and a.period_end + 7 and f.period_end - f.period_start >= 80
    order by f.period_end desc limit 1
  )
  select y.period_end, a.value + y.value - p.value, y.published_at
  from annual a join ytd y on true
  cross join lateral (
    select f.value from f
    where abs(f.period_start - (y.period_start - interval '1 year')::date) <= 7
      and abs(f.period_end - (y.period_end - interval '1 year')::date) <= 7
    order by abs(f.period_end - (y.period_end - interval '1 year')::date) limit 1
  ) p
  union all
  select a.period_end, a.value, a.published_at from annual a where not exists (select 1 from ytd)
$$;

create function fund_yoy(p_asset_id int, p_code text, p_as_of date, p_today date)
returns table (period_end date, value numeric, published_at date) language sql stable as $$
  with q as materialized (select * from fund_quarters(p_asset_id, p_code, p_as_of, p_today)),
  latest as (select * from q order by q.period_end desc limit 1)
  select l.period_end, (l.value / p.value - 1) * 100, l.published_at
  from latest l
  cross join lateral (
    select q.value from q where abs(q.period_end - (l.period_end - interval '1 year')::date) <= 7
    order by abs(q.period_end - (l.period_end - interval '1 year')::date) limit 1
  ) p
  where p.value > 0
$$;

-- migrate:down
drop function fund_yoy(int, text, date, date);
drop function fund_ttm(int, text, date, date);
