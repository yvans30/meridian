-- migrate:up
create table asset_identifiers (
  asset_id int not null references assets (id), scheme text not null, value text not null,
  primary key (asset_id, scheme)
);

create table asset_fiscal_calendar (
  asset_id int primary key references assets (id), fiscal_year_end text not null check (fiscal_year_end ~ '^[0-9]{4}$')
);

insert into sources (provider, name) values ('sec_edgar', 'SEC EDGAR');

insert into metrics (code, name, category, unit, kind, nature, aggregation_method) values
  ('REVENUE', 'Revenue', 'Fundamentals', 'usd', 'raw', 'flow', 'LAST'),
  ('NET_INCOME', 'Net income', 'Fundamentals', 'usd', 'raw', 'flow', 'LAST'),
  ('EPS_DILUTED', 'Diluted earnings per share', 'Fundamentals', 'usd', 'raw', 'flow', 'LAST'),
  ('OPERATING_INCOME', 'Operating income', 'Fundamentals', 'usd', 'raw', 'flow', 'LAST'),
  ('OPERATING_CASH', 'Operating cash flow', 'Fundamentals', 'usd', 'raw', 'flow', 'LAST'),
  ('CAPEX', 'Capital expenditure', 'Fundamentals', 'usd', 'raw', 'flow', 'LAST');

-- migrate:down
delete from metrics where code in ('REVENUE', 'NET_INCOME', 'EPS_DILUTED', 'OPERATING_INCOME', 'OPERATING_CASH', 'CAPEX');
delete from sources where provider = 'sec_edgar';
drop table asset_fiscal_calendar;
drop table asset_identifiers;
