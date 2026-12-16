**What broke:** a config change at 02:59 UTC raised the app's DB connection pool above what Postgres allows, so the app ran Postgres out of connections. The export couldn't get one and failed.

**Evidence (server.log, 2026-12-14):**
- Line 301, 00:02: the app connects to Postgres with `max_connections=100 pool_size=20`.
- Line 21961, 02:59:09: `[config] reloaded from /etc/app/prod.env by deploy 8f3c2a1 (DB_POOL_SIZE 20 -> 200, WORKERS 4 -> 8)`.
- There are no errors before that line. The first one is 26 seconds later, at 02:59:35.
- From then until 05:26 there are 900 errors in total:
  - 713 are `FATAL: sorry, too many clients already` from `10.0.3.12:5432`.
  - 186 are API requests timing out after 30s waiting for a DB connection.
  - 1 is the export failure.
- Line 40001, 05:26:34: `[nightly-export] job failed after 3 retries: could not acquire db connection`. The scheduler marked it FAILED, and the next run is 2026-12-15 02:00 UTC.

**Why it happens:** the pool is now 200 connections per process, and the number of workers doubled. Postgres only accepts 100 in total. With 8 workers that is up to 1,600 possible connections against a limit of 100. The pool never stabilized, and the export was starved along with the API.

The log has no export start or progress lines, so I can't say exactly when the job began or how far it got. Everything else points one way: the first error follows the config change, and every later failure has the same cause.

**Ignore:** the roughly 200 "slow query" warnings on `SELECT * FROM orders WHERE customer_id = $1` and the rate-limit warnings. They were already there at 00:00, before the problem, and look like background noise. The missing index on `orders.customer_id` is worth fixing later, but it didn't cause this.

**What to change:**
1. **Now:** roll back the change in `/etc/app/prod.env` (`DB_POOL_SIZE=20`, `WORKERS=4`) or redeploy the previous version, then re-run the nightly export by hand. It won't run again until 02:00 tomorrow.
2. **Size the pool against Postgres:** keep `pool_size × workers × app instances` comfortably below `max_connections` (100), with headroom for admin and other clients. If you really need more concurrency, put PgBouncer in front of Postgres, or raise `max_connections` deliberately with the memory cost in mind.
3. **Guard the config:** add a startup or reload check that refuses a pool configuration that exceeds the database limit. Roll config changes out to one instance first and watch for `too many clients` before going wide.
4. **Protect the export:** give it its own small reserved connection pool or a dedicated DB role so API load can't starve it. Also make it retry with backoff over a longer window than 3 quick retries, and alert on `[nightly-export] ... FAILED` so a failure doesn't go unnoticed for hours.
5. **Later:** add an index on `orders(customer_id)` to deal with the slow-query warnings.
