select id, ticker, asset_type from assets where asset_type in ('STOCK', 'ETF') order by ticker;
