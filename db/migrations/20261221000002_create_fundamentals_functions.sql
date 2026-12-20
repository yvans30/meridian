-- migrate:up
create function split_factor(p_asset_id int, p_published date, p_today date)
returns numeric language sql stable as $$
  select coalesce(product(ratio), 1) from corporate_actions
  where asset_id = p_asset_id and action_type = 'split' and ex_date > p_published and ex_date <= p_today
$$;

create function fund_facts(p_asset_id int, p_code text, p_as_of date, p_today date)
returns table (period_start date, period_end date, value numeric, published_at date) language sql stable as $$
  select o.period_start, o.period_end,
         case when p_code = 'EPS_DILUTED' then v.value / split_factor(p_asset_id, v.published, p_today)
              else v.value end, v.published
  from observations o join metrics m on m.id = o.metric_id
  cross join lateral (
    select value, (published_at at time zone 'UTC')::date as published from observation_vintages
    where observation_id = o.id and (published_at at time zone 'UTC')::date <= p_as_of
    order by published_at desc, revision_number desc limit 1
  ) v
  where o.asset_id = p_asset_id and m.code = p_code and o.period_start is not null
$$;

create function fund_quarters(p_asset_id int, p_code text, p_as_of date, p_today date)
returns table (period_end date, value numeric, published_at date) language sql stable as $$
  with f as materialized (select * from fund_facts(p_asset_id, p_code, p_as_of, p_today)),
  direct as (
    select f.period_end, f.value, f.published_at from f where f.period_end - f.period_start between 80 and 100
  ),
  derived as (
    select c.period_end, c.value - p.value as value, greatest(c.published_at, p.published_at) as published_at
    from f c join f p on p.period_start = c.period_start and p.period_end < c.period_end
      and abs(p.period_end - (c.period_end - interval '3 months')::date) <= 10
    where c.period_end - c.period_start > 100 and p_code <> 'EPS_DILUTED'
      and not exists (select 1 from direct d where abs(d.period_end - c.period_end) <= 10)
  )
  select * from direct union all select * from derived
$$;

create function fiscal_label(p_period_end date, p_fiscal_year_end text)
returns text language sql immutable as $$
  with nearest as (select (date_trunc('month', p_period_end + 15) - interval '1 day')::date as day),
  parts as (select extract(month from day)::int as m, extract(year from day)::int as y,
                   left(p_fiscal_year_end, 2)::int as fm from nearest)
  select 'T' || (((m - fm - 1 + 12) % 12) / 3 + 1) || ' ' || (y + case when m > fm then 1 else 0 end) from parts
$$;

-- migrate:down
drop function fiscal_label(date, text);
drop function fund_quarters(int, text, date, date);
drop function fund_facts(int, text, date, date);
drop function split_factor(int, date, date);
