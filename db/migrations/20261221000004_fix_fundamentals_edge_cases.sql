-- migrate:up
create or replace function fund_quarters(p_asset_id int, p_code text, p_as_of date, p_today date)
returns table (period_end date, value numeric, published_at date) language sql stable as $$
  with f as materialized (select * from fund_facts(p_asset_id, p_code, p_as_of, p_today)),
  direct as (
    select f.period_end, f.value, f.published_at from f where f.period_end - f.period_start between 80 and 120
  ),
  derived as (
    select c.period_end, c.value - p.value as value, greatest(c.published_at, p.published_at) as published_at
    from f c
    cross join lateral (
      select p.value, p.published_at from f p
      where p.period_start = c.period_start and c.period_end - p.period_end between 75 and 125
      order by p.period_end desc limit 1
    ) p
    where c.period_end - c.period_start > 120 and p_code <> 'EPS_DILUTED'
      and not exists (select 1 from direct d where abs(d.period_end - c.period_end) <= 10)
  )
  select * from direct union all select * from derived
$$;

create or replace function fiscal_label(p_period_end date, p_fiscal_year_end text)
returns text language sql immutable as $$
  with nearest as (select (date_trunc('month', p_period_end + 15) - interval '1 day')::date as day),
  year_end as (
    select extract(month from date_trunc('month', make_date(2001, left(p_fiscal_year_end, 2)::int,
                                                             right(p_fiscal_year_end, 2)::int) + 15)
                                     - interval '1 day')::int as fm
  ),
  parts as (select extract(month from day)::int as m, extract(year from day)::int as y, fm from nearest, year_end)
  select 'T' || (((m - fm - 1 + 12) % 12) / 3 + 1) || ' ' || (y + case when m > fm then 1 else 0 end) from parts
$$;

create or replace function fund_ttm(p_asset_id int, p_code text, p_as_of date, p_today date)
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
  select a.period_end, a.value, a.published_at from annual a
  where not exists (select 1 from ytd) and not exists (select 1 from f where f.period_end > a.period_end)
$$;

-- migrate:down
select 1;
