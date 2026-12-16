select a.ticker, a.name, a.asset_type, a.currency, min(p.trade_date), max(p.trade_date)
from assets a join prices p on p.asset_id = a.id
group by a.id
order by a.ticker;
