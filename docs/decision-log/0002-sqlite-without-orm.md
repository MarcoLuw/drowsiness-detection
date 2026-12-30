# 0002 - SQLite without an ORM

**Date:** 2026-12-30

**Context:** Each service stores one small table.

**Decision:** Python's built-in `sqlite3`, one database file per service. SQL stays in the repository classes and `tables.sql`.

**Consequences:** Nothing to install. There are no migrations: after changing a table, delete the database or change it by hand. Run one process per service.
