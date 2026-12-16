The deploy at 02:59 UTC on Dec 14 raised the app's DB pool to more connections than Postgres allows, so the export couldn't get a connection and failed.

**What happened**
- At 02:59:09 (L21961), deploy `8f3c2a1` reloaded `/etc/app/prod.env` with `DB_POOL_SIZE 20 -> 200` and `WORKERS 4 -> 8`. This was the last change before the first error.
- Postgres at 10.0.3.12 has `max_connections=100` (L301, logged at startup).
- At 02:59:35 the first errors appeared (L22012). The pool kept opening connections, and Postgres refused them with `FATAL: sorry, too many clients already` (pool=115/200, later 185/200). That error appears 713 times.
- 186 API requests also timed out waiting 30s for a connection.
- The nightly-export job retried 3 times, couldn't get a connection, and was marked FAILED at 05:26:34 (L40001). The next run is scheduled for 2026-12-15 02:00Z.

**What to change**
1. Roll back or fix the config now. Set `DB_POOL_SIZE` back to 20, or to a value where `workers x pool_size` plus other clients (cron jobs, the export, admin tools) stays well under 100.
2. If you need more connections, raise Postgres `max_connections` or put PgBouncer in front of it. Don't raise the app-side pool alone.
3. Add a check in deploy review or CI that fails when `workers x pool_size` is above the DB limit.
4. Alert on `too many clients` errors. The API was affected for about 2.5 hours before anyone noticed the export failure.
5. Re-run the export manually after the fix instead of waiting for the next schedule.

One caveat: I read the log through a summary of distinct errors plus the lines around the first failure, not line by line. The evidence for the deploy being the cause is the timing and the error text. I didn't see the deploy's own diff, so check that the 200 value was intended.
