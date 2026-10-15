-- migrate:up
create table sources (
  id int generated always as identity primary key, provider text not null unique, name text not null, license text
);

create table assets (
  id int generated always as identity primary key, ticker text not null unique, name text not null,
  asset_type text not null check (asset_type in
    ('STOCK', 'ETF', 'INDEX', 'BOND', 'FX', 'COMMODITY', 'CRYPTO', 'RATE', 'ECONOMIC_INDICATOR')),
  country text, currency text
);

create table metrics (
  id int generated always as identity primary key, code text not null unique, name text not null,
  category text not null, unit text not null, kind text not null check (kind in ('raw', 'derived')),
  nature text not null check (nature in ('stock', 'flow')),
  aggregation_method text not null
    check (aggregation_method in ('LAST', 'END_OF_PERIOD', 'AVERAGE', 'SUM', 'COMPOUND'))
);

create table prices (
  asset_id int not null references assets (id), trade_date date not null,
  source_id int not null references sources (id), close numeric not null, volume numeric,
  primary key (asset_id, trade_date)
);

create table observations (
  id bigint generated always as identity primary key,
  asset_id int not null references assets (id), metric_id int not null references metrics (id),
  source_id int not null references sources (id), period_start date, period_end date not null,
  check (period_start is null or period_start <= period_end),
  unique nulls not distinct (asset_id, metric_id, source_id, period_start, period_end)
);
create index observations_lookup on observations (asset_id, metric_id, period_end);

create table observation_vintages (
  id bigint generated always as identity primary key,
  observation_id bigint not null references observations (id), value numeric not null,
  published_at timestamptz not null,
  published_at_source text not null check (published_at_source in ('source', 'collected')),
  revision_number smallint not null, unique (observation_id, published_at), unique (observation_id, revision_number)
);

create table ingestion_runs (
  id bigint generated always as identity primary key, source_id int not null references sources (id),
  scope text not null, status text not null check (status in ('running', 'succeeded', 'failed')), error text,
  started_at timestamptz not null default now(), finished_at timestamptz
);

create function forbid_vintage_update() returns trigger language plpgsql as $$
begin
  raise exception 'observation_vintages is append-only';
end $$;

create trigger observation_vintages_no_update before update on observation_vintages
  for each row execute function forbid_vintage_update();

-- migrate:down
drop trigger observation_vintages_no_update on observation_vintages;
drop function forbid_vintage_update();
drop table ingestion_runs;
drop table observation_vintages;
drop table observations;
drop table prices;
drop table metrics;
drop table assets;
drop table sources;
