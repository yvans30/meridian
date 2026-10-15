-- migrate:up
insert into sources (provider, name) values ('fred', 'FRED / ALFRED');

insert into metrics (code, name, category, unit, kind, nature, aggregation_method) values
  ('PRICE_CLOSE', 'Closing price', 'Performance', 'currency', 'raw', 'stock', 'LAST'),
  ('VOLUME', 'Trading volume', 'Performance', 'shares', 'raw', 'flow', 'SUM'),
  ('FED_FUNDS', 'Federal funds effective rate', 'Macro', 'percent', 'raw', 'flow', 'AVERAGE'),
  ('US10Y', 'US 10 year Treasury yield', 'Macro', 'percent', 'raw', 'stock', 'END_OF_PERIOD'),
  ('CPI', 'Consumer price index', 'Macro', 'index', 'raw', 'flow', 'END_OF_PERIOD'),
  ('UNEMPLOYMENT', 'Unemployment rate', 'Macro', 'percent', 'raw', 'flow', 'END_OF_PERIOD'),
  ('GDP', 'Real gross domestic product', 'Macro', 'billions_usd', 'raw', 'flow', 'END_OF_PERIOD');

insert into assets (ticker, name, asset_type, country, currency) values
  ('US_FED_FUNDS', 'US Federal Funds Effective Rate', 'RATE', 'USA', 'USD'),
  ('US10Y', 'US 10 Year Treasury Yield', 'RATE', 'USA', 'USD'),
  ('US_CPI', 'US Consumer Price Index', 'ECONOMIC_INDICATOR', 'USA', 'USD'),
  ('US_UNEMPLOYMENT', 'US Unemployment Rate', 'ECONOMIC_INDICATOR', 'USA', 'USD'),
  ('US_GDP', 'US Real GDP', 'ECONOMIC_INDICATOR', 'USA', 'USD');

-- migrate:down
delete from assets where ticker in ('US_FED_FUNDS', 'US10Y', 'US_CPI', 'US_UNEMPLOYMENT', 'US_GDP');
delete from metrics where code in ('PRICE_CLOSE', 'VOLUME', 'FED_FUNDS', 'US10Y', 'CPI', 'UNEMPLOYMENT', 'GDP');
delete from sources where provider = 'fred';
