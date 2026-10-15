update ingestion_runs set status = %(status)s, error = %(error)s, finished_at = now() where id = %(run_id)s;
