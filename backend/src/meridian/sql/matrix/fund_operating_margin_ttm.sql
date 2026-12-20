select p.period_start, f.value, fiscal_label(f.period_end, c.fiscal_year_end) as label, f.published_at,
       f.published_at between p.period_start and p.period_end as is_new
from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s) p
left join asset_fiscal_calendar c on c.asset_id = %(asset_id)s
left join lateral (
  select i.period_end, i.value / r.value * 100 as value, greatest(i.published_at, r.published_at) as published_at
  from fund_ttm(%(asset_id)s, 'OPERATING_INCOME', least(p.period_end, %(today)s), %(today)s) i
  join fund_ttm(%(asset_id)s, 'REVENUE', least(p.period_end, %(today)s), %(today)s) r using (period_end)
  where r.value <> 0
) f on true
order by p.period_start;
