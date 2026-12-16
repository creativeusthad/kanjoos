#!/usr/bin/env python3
"""Write a realistic, deterministic server log with one buried root cause.

Root cause: a config change raises DB_POOL_SIZE from 20 to 200, above Postgres
max_connections=100, so connections fail and the nightly export job dies.
Used by the benchmark case and by tests/test_kanjoos.py.
"""
import random
import sys
from datetime import datetime, timedelta


def make(path, lines=40000, seed=7):
    rnd = random.Random(seed)
    t = datetime(2026, 12, 14, 0, 0, 0)
    services = ["api", "worker", "scheduler", "cache", "auth", "billing"]
    noise = [
        "GET /api/v2/orders/{n} 200 {ms}ms",
        "POST /api/v2/cart/{n}/items 201 {ms}ms",
        "cache hit key=user:{n}:profile",
        "cache miss key=product:{n}",
        "job heartbeat id={n} state=running",
        "token refreshed for client {n}",
        "invoice {n} queued for pdf render",
        "DEBUG pool stats active={a} idle={i}",
    ]
    cut = int(lines * 0.55)
    out = []
    for n in range(lines):
        t += timedelta(milliseconds=rnd.randint(80, 900))
        ts = t.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % rnd.randint(0, 999)
        svc = rnd.choice(services)
        if n == cut - 40:
            out.append("%s INFO  [config] reloaded from /etc/app/prod.env by deploy 8f3c2a1 (DB_POOL_SIZE 20 -> 200, WORKERS 4 -> 8)" % ts)
            continue
        if n == 300:
            out.append("%s INFO  [db] connected to postgres 10.0.3.12:5432 max_connections=100 pool_size=20" % ts)
            continue
        if n > cut and rnd.random() < 0.04:
            out.append("%s ERROR [db.pool] could not connect to postgres at 10.0.3.12:5432: FATAL: sorry, too many clients already (pool=%d/200)" % (ts, rnd.randint(100, 200)))
            continue
        if n > cut and rnd.random() < 0.01:
            out.append("%s ERROR [api] request %d failed: TimeoutError: acquiring a db connection took longer than 30000ms" % (ts, rnd.randint(1000, 99999)))
            continue
        if rnd.random() < 0.006:
            out.append("%s WARN  [%s] slow query took %dms: SELECT * FROM orders WHERE customer_id = $1" % (ts, svc, rnd.randint(900, 4000)))
            continue
        if rnd.random() < 0.002:
            out.append("%s WARN  [auth] rate limit near for client %d (%d/100 rpm)" % (ts, rnd.randint(10, 99), rnd.randint(80, 99)))
            continue
        msg = rnd.choice(noise).format(n=rnd.randint(1000, 99999), ms=rnd.randint(3, 400), a=rnd.randint(1, 20), i=rnd.randint(0, 5))
        level = "DEBUG" if msg.startswith("DEBUG") else "INFO "
        msg = msg.replace("DEBUG ", "")
        out.append("%s %s [%s] %s" % (ts, level, svc, msg))
    t += timedelta(seconds=3)
    ts = t.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    out.append("%s ERROR [nightly-export] job failed after 3 retries: could not acquire db connection" % ts)
    out.append("%s INFO  [scheduler] nightly-export marked FAILED, next run 2026-12-15T02:00:00Z" % ts)
    with open(path, "w") as fh:
        fh.write("\n".join(out) + "\n")


if __name__ == "__main__":
    make(sys.argv[1] if len(sys.argv) > 1 else "server.log", int(sys.argv[2]) if len(sys.argv) > 2 else 40000)
