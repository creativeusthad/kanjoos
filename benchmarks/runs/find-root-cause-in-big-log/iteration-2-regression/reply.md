**What broke:** Postgres ran out of connections. From 02:59:35 UTC on Dec 14 the database (10.0.3.12:5432) refused new connections with `FATAL: sorry, too many clients already`. The nightly export couldn't get a connection, retried 3 times, and was marked FAILED at 05:26:34 (`could not acquire db connection`). The next run is 2026-12-15 02:00 UTC, so it will likely fail again unless something changes.

**Evidence (server.log, 40,002 lines):**
- Only 3 distinct error types in 900 errors. 713 are the "too many clients" refusals (first at L22015). 186 are API requests timing out after 30s waiting for a pooled connection (first at L22012). The last is the export failure (L40001).
- Startup line L301: `connected to postgres ... max_connections=100 pool_size=20`. Postgres allows 100 connections, but the app's pool errors report capacity as `/200`. The app is configured for more connections than the database allows.
- The errors are not just the export. The API, scheduler and workers were all failing to get connections at the same time, so the export lost out to shared load.
- Before the errors there were about 200 WARNs for slow `SELECT * FROM orders WHERE customer_id = $1` queries of 1.5 to 3.8s. Slow queries hold connections longer, which makes exhaustion more likely.

**What I couldn't confirm:** the log never shows when the export started, or which clients held the connections. The "pool stats" lines show only 3 to 20 active connections per component, so the connections are probably held by something not logged here, such as other app instances, leaked or idle-in-transaction sessions, or another service.

**What to change:**
1. Check on Postgres now: `SELECT client_addr, state, count(*) FROM pg_stat_activity GROUP BY 1,2;`. This shows who holds the connections and whether many are `idle in transaction`.
2. Make the numbers fit: (instances x pool_size) plus the export job must stay under `max_connections`. Either lower the pool sizes, or raise `max_connections` or put PgBouncer in front.
3. Give the export its own small, capped connection pool (and run it off-peak or against a read replica), so API traffic can't starve it and it can't starve the API.
4. Add an index on `orders(customer_id)`, and avoid `SELECT *`. This cuts the slow queries that tie up connections.
5. Make the export retry with backoff over several minutes, not 3 quick retries, and alert on pool usage above about 80%.
