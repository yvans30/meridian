insert into asset_identifiers (asset_id, scheme, value)
select id, 'cik', %(cik)s::text from assets where ticker = %(ticker)s
on conflict (asset_id, scheme) do update set value = excluded.value;
