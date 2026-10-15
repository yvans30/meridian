select id, observation_id, value, published_at, published_at_source, revision_number
from observation_vintages where observation_id = %(observation_id)s
order by published_at desc, revision_number desc limit 1;
