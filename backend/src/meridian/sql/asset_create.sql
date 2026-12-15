insert into assets (ticker, name, asset_type, country, currency)
values (%(ticker)s, %(name)s, %(asset_type)s, %(country)s, %(currency)s)
returning id, ticker, asset_type;
