with pub as materialized (
  select published from fund_publications(%(asset_id)s, array['CAPEX', 'OPERATING_CASH'])
), p as (
  select p.*, (select max(published) from pub where published <= least(p.period_end, %(today)s)) as known
  from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s) p
), f as (
  select d.known, t.* from (select distinct known from p where known is not null) d
  cross join lateral (
    with o as (select * from fund_quarters(%(asset_id)s, 'OPERATING_CASH', d.known, %(today)s)),
    k as (select * from fund_quarters(%(asset_id)s, 'CAPEX', d.known, %(today)s))
    select o.period_end, o.value - k.value as value, greatest(o.published_at, k.published_at) as published_at
    from o join k using (period_end) order by period_end desc limit 1
  ) t
)
select p.period_start, f.value, fiscal_label(f.period_end, c.fiscal_year_end) as label, f.published_at,
       f.published_at between p.period_start and p.period_end as is_new
from p
left join asset_fiscal_calendar c on c.asset_id = %(asset_id)s
left join f on f.known = p.known
order by p.period_start;
