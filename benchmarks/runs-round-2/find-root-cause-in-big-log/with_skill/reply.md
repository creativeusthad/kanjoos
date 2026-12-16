**Cause:** a config change exhausted Postgres connections. The nightly export then couldn't get one and failed.

**What happened (server.log, 2026-12-14 UTC):**
- 02:59:09 (L21961): deploy `8f3c2a1` reloaded `/etc/app/prod.env` with `DB_POOL_SIZE` 20 -> 200 and `WORKERS` 4 -> 8. This is the last change before the first error.
- The database at 10.0.3.12:5432 has `max_connections=100` (L301). A pool of 200, multiplied across 8 workers, can't fit.
- 02:59:35 (L22012): the first error, `acquiring a db connection took longer than 30000ms`.
- From 02:59:37 on, Postgres refuses connections with `FATAL: sorry, too many clients already`. The log has 713 of these and 186 API timeouts.
- 05:26:34 (L40001): `nightly-export job failed after 3 retries: could not acquire db connection`. The scheduler marked it FAILED, and the next run is 2026-12-15 02:00Z.

**What to change:**
1. Re-run the export now, or let it run tonight. Confirm the pool fix below is live first, or it will fail again.
2. Roll back or correct the pool size. Keep `workers x DB_POOL_SIZE` well under Postgres `max_connections`, with headroom for admin and other clients. For example, 8 workers x 8 = 64 against a limit of 100. Or raise `max_connections` on purpose, or put PgBouncer in front of the database, and size the pool from that.
3. Add a check in the deploy or config-reload step that rejects a pool size that, with the worker count, exceeds the DB limit.
4. Alert on pool saturation and on "too many clients" errors. This failure started at 02:59 and nobody found out until the export was marked failed at 05:26.
5. Give the export job its own small, reserved connection allowance. Retries over about 2.5 hours didn't help, so make the job fail fast and page someone when it can't connect.

The log doesn't show how the 8 workers share the pool. The pool=115/200 line suggests each worker has its own pool, so check that when you pick the new numbers.
