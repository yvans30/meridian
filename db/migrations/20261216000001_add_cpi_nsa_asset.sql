-- migrate:up
insert into assets (ticker, name, asset_type, country, currency) values
  ('US_CPI_NSA', 'US Consumer Price Index, not seasonally adjusted', 'ECONOMIC_INDICATOR', 'USA', 'USD');

-- migrate:down
delete from assets where ticker = 'US_CPI_NSA';
