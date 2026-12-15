insert into corporate_actions as c (asset_id, ex_date, action_type, source_id, ratio)
values (%(asset_id)s, %(ex_date)s, %(action_type)s, %(source_id)s, %(ratio)s)
on conflict (asset_id, ex_date, action_type) do update set source_id = excluded.source_id, ratio = excluded.ratio
  where c.ratio is distinct from excluded.ratio
returning (xmax = 0) as inserted;
