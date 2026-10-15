select exists (
  select 1 from observation_vintages
  where observation_id = %(observation_id)s and published_at = %(published_at)s
) as present;
