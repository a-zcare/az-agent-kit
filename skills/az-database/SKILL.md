---
name: az-database
description: Use for database design and operations, including schemas, indexes, slow queries, safe migrations, constraints, backups and choosing between relational and other stores.
---

Protect the data first, then make it fast.

Design:
- Model the real entities and their rules. Use primary keys, foreign keys, NOT NULL, unique and check constraints so the database rejects bad data, not only the application.
- Pick types precisely: timestamps with time zone, numeric (not float) for money, enums or lookup tables for fixed sets, JSON only for truly flexible parts.
- Name tables and columns consistently. Add created and updated timestamps where they help debugging.
- Choose a relational database by default; pick another store only for a measured need (search, time series, cache, queue).

Queries and indexes: find slow queries from logs or statistics views, read the plan with EXPLAIN (ANALYZE on a copy, not on production for writes), and index for the actual filters, joins and sort order. Avoid N+1 queries from the ORM, select only needed columns, paginate with keys rather than large offsets. Every index costs writes and space; remove unused ones.

Migrations:
- One versioned migration per change, applied by the project's tool (Prisma, Alembic, Flyway, Rails, plain SQL) and tested on a copy of realistic data.
- Large tables: add nullable columns, backfill in batches, then add constraints; create indexes concurrently where supported; avoid long locks.
- Expand and contract for renames and drops: add the new shape, deploy code that uses both, migrate, then remove the old shape in a later release.
- A backup before risky migrations and a written rollback.

Access and safety: least-privilege roles for the application, row-level security where several tenants share tables, no credentials in code, and connection pooling under load.

Never run destructive statements (DROP, TRUNCATE, DELETE without a tested WHERE) or migrations on production without the owner's approval and a verified backup.
