-- migrate:up
alter table assets add column tracked boolean not null default true;

create table asset_sync (
  asset_id int primary key references assets (id),
  fundamentals text not null check (fundamentals in ('pending', 'done', 'failed', 'none')),
  updated_at timestamptz not null default now()
);

-- migrate:down
drop table asset_sync;
alter table assets drop column tracked;
