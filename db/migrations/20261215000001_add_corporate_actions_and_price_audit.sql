-- migrate:up
create table corporate_actions (
  asset_id int not null references assets (id), ex_date date not null, action_type text not null,
  source_id int not null references sources (id), ratio numeric, amount numeric,
  primary key (asset_id, ex_date, action_type),
  check (action_type = 'split' and ratio is not null and ratio > 0)
);

create table price_revisions (
  id bigint generated always as identity primary key, asset_id int not null references assets (id),
  trade_date date not null, operation text not null check (operation in ('update', 'delete')),
  old_close numeric not null, old_volume numeric, new_close numeric, new_volume numeric,
  changed_at timestamptz not null default now()
);

create table corporate_action_revisions (
  id bigint generated always as identity primary key, asset_id int not null references assets (id),
  ex_date date not null, action_type text not null, operation text not null check (operation in ('update', 'delete')),
  old_ratio numeric not null, new_ratio numeric, changed_at timestamptz not null default now()
);

create function audit_price_change() returns trigger language plpgsql as $$
begin
  if tg_op = 'DELETE' or (old.close, old.volume) is distinct from (new.close, new.volume) then
    insert into price_revisions (asset_id, trade_date, operation, old_close, old_volume, new_close, new_volume)
    values (old.asset_id, old.trade_date, lower(tg_op), old.close, old.volume, new.close, new.volume);
  end if;
  return null;
end $$;

create trigger prices_audit after update or delete on prices for each row execute function audit_price_change();

create function audit_corporate_action_change() returns trigger language plpgsql as $$
begin
  if tg_op = 'DELETE' or old.ratio is distinct from new.ratio then
    insert into corporate_action_revisions (asset_id, ex_date, action_type, operation, old_ratio, new_ratio)
    values (old.asset_id, old.ex_date, old.action_type, lower(tg_op), old.ratio, new.ratio);
  end if;
  return null;
end $$;

create trigger corporate_actions_audit after update or delete on corporate_actions
  for each row execute function audit_corporate_action_change();

insert into sources (provider, name) values ('massive', 'Massive');

-- migrate:down
delete from sources where provider = 'massive';
drop trigger prices_audit on prices;
drop function audit_price_change();
drop table corporate_action_revisions;
drop table price_revisions;
drop table corporate_actions;
drop function audit_corporate_action_change();
