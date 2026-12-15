update ingestion_runs set status = %(status)s, error = %(error)s, finished_at = clock_timestamp() where id = %(run_id)s;
