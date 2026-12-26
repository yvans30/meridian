with pub as materialized (
  select published from fund_publications(%(asset_id)s, array['OPERATING_INCOME', 'REVENUE'])
), p as (
  select p.*, (select max(published) from pub where published <= least(p.period_end, %(today)s)) as known
  from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s) p
), f as (
  select d.known, t.* from (select distinct known from p where known is not null) d
  cross join lateral (
    select i.period_end, i.value / r.value * 100 as value, greatest(i.published_at, r.published_at) as published_at
    from fund_ttm(%(asset_id)s, 'OPERATING_INCOME', d.known, %(today)s) i
    join fund_ttm(%(asset_id)s, 'REVENUE', d.known, %(today)s) r using (period_end)
    where r.value <> 0
  ) t
)
select p.period_start, f.value, fiscal_label(f.period_end, c.fiscal_year_end) as label, f.published_at,
       f.published_at between p.period_start and p.period_end as is_new
from p
left join asset_fiscal_calendar c on c.asset_id = %(asset_id)s
left join f on f.known = p.known
order by p.period_start;
