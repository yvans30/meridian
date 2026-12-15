insert into prices as p (asset_id, trade_date, source_id, close, volume)
values (%(asset_id)s, %(trade_date)s, %(source_id)s, %(close)s, %(volume)s)
on conflict (asset_id, trade_date) do update
  set source_id = excluded.source_id, close = excluded.close, volume = excluded.volume
  where (p.close, p.volume) is distinct from (excluded.close, excluded.volume)
returning (xmax = 0) as inserted;
