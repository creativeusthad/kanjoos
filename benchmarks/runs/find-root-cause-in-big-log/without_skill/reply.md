The nightly export failed because Postgres ran out of connections, and a config change deployed shortly before made that happen.

**What happened (all times 2026-12-14 UTC)**
- 00:02: the app connected to Postgres 10.0.3.12 with `pool_size=20`. The server's `max_connections` is 100. There were no errors before the config change.
- 02:59:09: deploy `8f3c2a1` reloaded `/etc/app/prod.env` and changed `DB_POOL_SIZE` from 20 to 200 and `WORKERS` from 4 to 8.
- 02:59:35: the first API timeout appeared ("acquiring a db connection took longer than 30000ms"). The first `FATAL: sorry, too many clients already` from Postgres followed at 02:59:37, about 25 seconds after the deploy.
- 02:59 to 05:26: there were 713 `db.pool` errors and 186 `api` errors, all with this same symptom, and they never cleared.
- 05:26:34: `nightly-export` failed after 3 retries with "could not acquire db connection". The scheduler marked it FAILED, and the next run is 2026-12-15 02:00Z.

**Why the change broke it**
The pool was raised to 200 per process, and the worker count was doubled. That asks Postgres for far more connections than the 100 it allows. Once the server hit its limit it refused new connections, so the export could not get one even after retries. Some `pool=N/200` figures in the errors show the app believing it had room, so the app's pool limit was no longer protecting the database.

**What to change**
1. **Fix now:** roll back or correct `DB_POOL_SIZE` and `WORKERS`. Keep (pool size x workers x app instances) comfortably under 100, leaving headroom for admin, migrations and other clients. Then re-run the export manually. Today's run is already missed, so confirm the 02:00Z run on the 15th isn't hitting the same state.
2. **Fix the sizing:** pick the pool size from the database limit. A pool of about 20 per instance worked until this deploy. If you really need more concurrency, raise `max_connections` on Postgres or put PgBouncer in front of it, not just the app pool.
3. **Protect the export:** give the nightly job its own small, reserved connection pool or a dedicated DB role, so API load can't starve it.
4. **Alert and guard:** alert on `too many clients` errors and on connection use above about 80% of `max_connections`. Add a deploy or CI check that rejects pool and worker settings that would exceed the DB limit.
5. **Retries:** 3 retries over a short window gave up too fast. Add backoff and a longer retry window, plus an alert when a nightly job is marked FAILED.

I only had the app log. I didn't see the Postgres logs or the actual number of app instances, so I haven't confirmed the connection total behind the 100 limit. The timing and error pattern point clearly at this deploy.
