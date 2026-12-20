insert into asset_fiscal_calendar (asset_id, fiscal_year_end)
select id, %(fiscal_year_end)s from assets where ticker = %(ticker)s
on conflict (asset_id) do update set fiscal_year_end = excluded.fiscal_year_end;
