select id, ticker, asset_type, listed_on from assets where asset_type in ('STOCK', 'ETF') order by ticker;
