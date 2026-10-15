insert into observation_vintages (observation_id, value, published_at, published_at_source, revision_number)
select %(observation_id)s, %(value)s, %(published_at)s, %(published_at_source)s, coalesce(max(revision_number) + 1, 0)
from observation_vintages where observation_id = %(observation_id)s
returning id, observation_id, value, published_at, published_at_source, revision_number;
