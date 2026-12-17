insert into assets (ticker, name, asset_type, country, currency, listed_on)
values (%(ticker)s, %(name)s, %(asset_type)s, %(country)s, %(currency)s, %(listed_on)s)
returning id, ticker, asset_type, listed_on;
