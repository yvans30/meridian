select i.value::bigint from asset_identifiers i join assets a on a.id = i.asset_id
where a.ticker = %(ticker)s and i.scheme = 'cik';
