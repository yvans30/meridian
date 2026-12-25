-- migrate:up
-- A session after the date of knowledge was not known on that date.
create or replace function adjusted_prices(p_today date)
returns table (asset_id int, trade_date date, close numeric, volume numeric) language sql stable as $$
  select p.asset_id, p.trade_date, p.close / s.factor, p.volume * s.factor
  from prices p
  cross join lateral (
    select product(c.ratio) as factor from corporate_actions c
    where c.asset_id = p.asset_id and c.action_type = 'split' and c.ex_date > p.trade_date and c.ex_date <= p_today
  ) s
  where p.trade_date <= p_today
$$;

-- migrate:down
create or replace function adjusted_prices(p_today date)
returns table (asset_id int, trade_date date, close numeric, volume numeric) language sql stable as $$
  select p.asset_id, p.trade_date, p.close / s.factor, p.volume * s.factor
  from prices p
  cross join lateral (
    select product(c.ratio) as factor from corporate_actions c
    where c.asset_id = p.asset_id and c.action_type = 'split' and c.ex_date > p.trade_date and c.ex_date <= p_today
  ) s
$$;
