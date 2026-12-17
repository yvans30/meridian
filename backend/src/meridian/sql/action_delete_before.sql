delete from corporate_actions where asset_id = %(asset_id)s and ex_date < %(day)s;
