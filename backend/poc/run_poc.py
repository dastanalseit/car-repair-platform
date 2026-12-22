"""Proof of concept for risk R-06: simultaneous writes to the same request.

Experiment 1. Two reviews for one completed request arrive at the same time.
  naive       check that no review exists, then insert, no database rule
  constraint  insert, a UNIQUE constraint rejects the second row (used in the product)
  lock        lock the request row, check, then insert, no UNIQUE constraint
Experiment 2. The specialist accepts a new request while the customer cancels it.
  naive       read the status, check it, then save
  lock        the same steps with the request row locked (used in the product)

Each variant runs with and without a pause between "check" and "write". The pause
makes the two transactions overlap every time, so the result does not depend on luck.

Run from backend/:  python -m poc.run_poc
The script uses its own tables with the prefix poc_ and drops them at the end.
"""
import argparse
import csv
import os
import platform
import statistics
import threading
import time
from pathlib import Path

import psycopg

DSN = {
    "dbname": os.environ.get("POSTGRES_DB", "car_repair"),
    "user": os.environ.get("POSTGRES_USER", "car_repair"),
    "password": os.environ.get("POSTGRES_PASSWORD", "car_repair"),
    "host": os.environ.get("POSTGRES_HOST", "localhost"),
    "port": os.environ.get("POSTGRES_PORT", "5432"),
}
TABLES = """
DROP TABLE IF EXISTS poc_review_unique, poc_review_plain, poc_event, poc_request;
CREATE TABLE poc_request (id serial PRIMARY KEY, status text NOT NULL);
CREATE TABLE poc_review_plain (id serial PRIMARY KEY, request_id int NOT NULL, score int NOT NULL);
CREATE TABLE poc_review_unique (id serial PRIMARY KEY, request_id int NOT NULL UNIQUE, score int NOT NULL);
CREATE TABLE poc_event (id serial PRIMARY KEY, request_id int NOT NULL, from_status text, to_status text);
"""


def add_review(db, request_id, variant, pause):
    """Return 'saved' or 'rejected'."""
    try:
        with db.transaction():
            lock = " FOR UPDATE" if variant == "lock" else ""
            db.execute(f"SELECT status FROM poc_request WHERE id = %s{lock}", [request_id])
            table = "poc_review_unique" if variant == "constraint" else "poc_review_plain"
            if variant != "constraint":
                query = f"SELECT 1 FROM {table} WHERE request_id = %s"
                if db.execute(query, [request_id]).fetchone():
                    return "rejected"
            time.sleep(pause)
            db.execute(f"INSERT INTO {table} (request_id, score) VALUES (%s, 5)", [request_id])
        return "saved"
    except psycopg.errors.UniqueViolation:
        return "rejected"


def change_status(db, request_id, variant, pause, new_status):
    """Both actions are allowed only from 'new'. Return 'saved' or 'rejected'."""
    with db.transaction():
        lock = " FOR UPDATE" if variant == "lock" else ""
        query = f"SELECT status FROM poc_request WHERE id = %s{lock}"
        status = db.execute(query, [request_id]).fetchone()[0]
        if status != "new":
            return "rejected"
        time.sleep(pause)
        db.execute("UPDATE poc_request SET status = %s WHERE id = %s", [new_status, request_id])
        db.execute(
            "INSERT INTO poc_event (request_id, from_status, to_status) VALUES (%s, %s, %s)",
            [request_id, status, new_status],
        )
    return "saved"


def run_pair(connections, calls):
    """Start both calls at the same moment. Return the results and the time in ms."""
    barrier = threading.Barrier(3)
    results = [None, None]

    def work(i):
        barrier.wait()
        try:
            results[i] = calls[i](connections[i])
        except Exception as error:  # an unexpected error is a failed trial, so record it
            results[i] = type(error).__name__

    threads = [threading.Thread(target=work, args=(i,)) for i in range(2)]
    for thread in threads:
        thread.start()
    barrier.wait()
    started = time.perf_counter()
    for thread in threads:
        thread.join()
    return results, (time.perf_counter() - started) * 1000


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=20)
    parser.add_argument("--pause-ms", type=float, default=50)
    parser.add_argument("--out", default=str(Path(__file__).parent / "results"))
    args = parser.parse_args()

    rows, summary = [], []
    with psycopg.connect(**DSN, autocommit=True) as main_db, psycopg.connect(
        **DSN, autocommit=True
    ) as a, psycopg.connect(**DSN, autocommit=True) as b:
        main_db.execute(TABLES)
        plan = [("1 double review", v) for v in ("naive", "constraint", "lock")]
        plan += [("2 accept and cancel", v) for v in ("naive", "lock")]
        for experiment, variant in plan:
            for pause_ms in (0, args.pause_ms):
                passed, times = 0, []
                for trial in range(1, args.trials + 1):
                    first = experiment.startswith("1")
                    status = "completed" if first else "new"
                    request_id = main_db.execute(
                        "INSERT INTO poc_request (status) VALUES (%s) RETURNING id", [status]
                    ).fetchone()[0]
                    pause = pause_ms / 1000
                    if first:
                        calls = [lambda db: add_review(db, request_id, variant, pause)] * 2
                        table = "poc_review_unique" if variant == "constraint" else "poc_review_plain"
                    else:
                        calls = [
                            lambda db: change_status(db, request_id, variant, pause, "accepted"),
                            lambda db: change_status(db, request_id, variant, pause, "cancelled"),
                        ]
                        table = "poc_event"
                    results, ms = run_pair((a, b), calls)
                    saved = main_db.execute(
                        f"SELECT count(*) FROM {table} WHERE request_id = %s", [request_id]
                    ).fetchone()[0]
                    ok = saved == 1 and sorted(results) == ["rejected", "saved"]
                    passed += ok
                    times.append(ms)
                    rows.append(
                        [experiment, variant, pause_ms, trial, *results, saved, round(ms, 2), ok]
                    )
                summary.append(
                    [experiment, variant, pause_ms, args.trials, passed, args.trials - passed,
                     round(statistics.median(times), 1)]
                )
        server = main_db.execute("SHOW server_version").fetchone()[0]
        isolation = main_db.execute("SHOW default_transaction_isolation").fetchone()[0]
        main_db.execute("DROP TABLE poc_review_unique, poc_review_plain, poc_event, poc_request")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "trials.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["experiment", "variant", "pause_ms", "trial", "call_a", "call_b",
                         "rows_saved", "time_ms", "passed"])
        writer.writerows(rows)

    lines = [
        f"PostgreSQL {server}, isolation level: {isolation}",
        f"Python {platform.python_version()}, {platform.system()}, {os.cpu_count()} CPU cores",
        "",
        f"{'experiment':<22}{'variant':<12}{'pause ms':>9}{'trials':>8}{'passed':>8}"
        f"{'failed':>8}{'median ms':>11}",
    ]
    lines += [f"{e:<22}{v:<12}{p:>9g}{n:>8}{ok:>8}{bad:>8}{ms:>11}"
              for e, v, p, n, ok, bad, ms in summary]
    text = "\n".join(lines) + "\n"
    (out / "summary.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
