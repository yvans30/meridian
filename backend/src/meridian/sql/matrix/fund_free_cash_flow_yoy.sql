select p.period_start, f.value, fiscal_label(f.period_end, c.fiscal_year_end) as label, f.published_at,
       f.published_at between p.period_start and p.period_end as is_new
from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s) p
left join asset_fiscal_calendar c on c.asset_id = %(asset_id)s
left join lateral (
  with o as (select * from fund_quarters(%(asset_id)s, 'OPERATING_CASH', least(p.period_end, %(today)s), %(today)s)),
  k as (select * from fund_quarters(%(asset_id)s, 'CAPEX', least(p.period_end, %(today)s), %(today)s)),
  s as (select o.period_end, o.value - k.value as value, greatest(o.published_at, k.published_at) as published_at
        from o join k using (period_end)),
  latest as (select * from s order by period_end desc limit 1)
  select l.period_end, (l.value / b.value - 1) * 100 as value, l.published_at
  from latest l
  cross join lateral (
    select s.value from s where abs(s.period_end - (l.period_end - interval '1 year')::date) <= 7
    order by abs(s.period_end - (l.period_end - interval '1 year')::date) limit 1
  ) b
  where b.value > 0
) f on true
order by p.period_start;
