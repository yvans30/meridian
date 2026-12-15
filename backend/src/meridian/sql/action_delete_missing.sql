delete from corporate_actions
where asset_id = %(asset_id)s and source_id = %(source_id)s and ex_date <> all(%(keep)s::date[]);
