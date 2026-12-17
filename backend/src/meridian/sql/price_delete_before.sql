delete from prices where asset_id = %(asset_id)s and trade_date < %(day)s;
