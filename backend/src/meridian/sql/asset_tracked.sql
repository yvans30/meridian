select id, ticker, asset_type, listed_on from assets where asset_type in ('STOCK', 'ETF') and tracked order by ticker;
