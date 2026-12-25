FROM ghcr.io/amacneil/dbmate:2
COPY migrations /db/migrations
ENV DBMATE_MIGRATIONS_DIR=/db/migrations DBMATE_NO_DUMP_SCHEMA=true
CMD ["--wait", "up"]
