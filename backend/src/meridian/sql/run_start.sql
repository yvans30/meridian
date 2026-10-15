insert into ingestion_runs (source_id, scope, status) values (%(source_id)s, %(scope)s, 'running') returning id;
