-- migrate:up
alter table assets add column listed_on date;

-- migrate:down
alter table assets drop column listed_on;
