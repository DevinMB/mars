#!/usr/bin/env python3
"""Runtime smoke test for the mars-flink image in CI.

Submits two real streaming SQL jobs through Flink SQL Gateway against a real
Kafka broker and CouchDB instance:
  1. Kafka -> Kafka (exercises flink-connector-kafka + kafka-clients end to end)
  2. Kafka -> MiniBatch -> Rank -> GroupAggregate -> LEFT JOIN -> CouchDB sink
     with sink.delete-mode='ignore' (exercises stateful changelog + mars-connectors)

Fails if either job restarts, fails to complete >= 2 checkpoints, or if the
TaskManager crashes.
"""
from __future__ import annotations

import http.client
import json
import os
import time
from urllib.parse import urlsplit

FLINK = os.environ.get("FLINK_URL", "http://127.0.0.1:8081").rstrip("/")
GATEWAY = os.environ.get("GATEWAY_URL", "http://127.0.0.1:8083").rstrip("/")
KAFKA = os.environ.get("KAFKA_BOOTSTRAP", "kafka:9092")
COUCH = os.environ.get("COUCH_URL", "http://couchdb:5984")
COUCH_HOST = os.environ.get("COUCH_HOST_URL", "http://127.0.0.1:5984").rstrip("/")
COUCH_USER = os.environ.get("COUCH_USER", "admin")
COUCH_PASS = os.environ.get("COUCH_PASS", "smoke")


def req(method: str, url: str, body: dict | None = None, headers: dict | None = None) -> dict:
    parts = urlsplit(url)
    conn = http.client.HTTPConnection(parts.hostname, parts.port, timeout=30)
    try:
        path = parts.path + (f"?{parts.query}" if parts.query else "")
        data = json.dumps(body).encode() if body is not None else None
        hdrs = {"Content-Type": "application/json", **(headers or {})}
        conn.request(method, path, body=data, headers=hdrs)
        resp = conn.getresponse()
        raw = resp.read().decode(errors="replace")
        if resp.status >= 400:
            raise RuntimeError(f"HTTP {resp.status} {method} {url}: {raw[:4000]}")
        return json.loads(raw) if raw else {}
    finally:
        conn.close()


def wait_ready(name: str, url: str, timeout: int = 90) -> None:
    deadline = time.time() + timeout
    last = ""
    while time.time() < deadline:
        try:
            req("GET", url)
            print(f"{name} ready")
            return
        except Exception as exc:
            last = str(exc)
            time.sleep(2)
    raise SystemExit(f"{name} not ready at {url}: {last}")


def execute(session: str, sql: str) -> str | None:
    out = req("POST", f"{GATEWAY}/v1/sessions/{session}/statements", {"statement": sql})
    op = out["operationHandle"]
    deadline = time.time() + 90
    while time.time() < deadline:
        st = req("GET", f"{GATEWAY}/v1/sessions/{session}/operations/{op}/status")["status"]
        if st == "FINISHED":
            res = req("GET", f"{GATEWAY}/v1/sessions/{session}/operations/{op}/result/0")
            rows = (res.get("results") or {}).get("data") or []
            if rows and rows[0].get("fields"):
                val = str(rows[0]["fields"][0])
                if len(val) == 32 and all(c in "0123456789abcdef" for c in val):
                    return val
            return None
        if st == "ERROR":
            try:
                err = req("GET", f"{GATEWAY}/v1/sessions/{session}/operations/{op}/result/0")
            except Exception as e:
                err = str(e)
            raise SystemExit(f"SQL failed:\n{sql}\nError: {err}")
        time.sleep(0.5)
    raise SystemExit(f"SQL timed out: {sql}")


def submit_pipeline(name: str, statements: list[str]) -> str:
    sess = req("POST", f"{GATEWAY}/v1/sessions", {"properties": {
        "pipeline.name": f"smoke:{name}",
        "execution.checkpointing.interval": "5s",
        "execution.checkpointing.min-pause": "2s",
    }})["sessionHandle"]
    try:
        jid = None
        for sql in statements:
            got = execute(sess, sql)
            if got:
                jid = got
        if not jid:
            raise SystemExit(f"No job id returned for {name}")
        print(f"Submitted {name} -> {jid}")
        return jid
    finally:
        try:
            req("DELETE", f"{GATEWAY}/v1/sessions/{sess}")
        except Exception:
            pass


def main() -> None:
    wait_ready("Flink JobManager", f"{FLINK}/overview")
    wait_ready("Flink SQL Gateway", f"{GATEWAY}/v1/info")
    wait_ready("CouchDB", f"{COUCH_HOST}/_up")

    # Wait for TaskManager to register.
    deadline = time.time() + 60
    while time.time() < deadline:
        ov = req("GET", f"{FLINK}/overview")
        if ov.get("taskmanagers", 0) >= 1 and ov.get("slots-available", 0) >= 2:
            print(f"Cluster ready: {ov}")
            break
        time.sleep(2)
    else:
        raise SystemExit("No TaskManager registered with JobManager")

    # 1. Kafka -> Kafka streaming smoke job.
    kafka_job = submit_pipeline("kafka_echo", [
        f"""CREATE TABLE obs_in (
            station_id STRING,
            `stream` STRING,
            ts BIGINT,
            val DOUBLE
        ) WITH (
            'connector' = 'kafka',
            'topic' = 'smoke-obs',
            'properties.bootstrap.servers' = '{KAFKA}',
            'properties.group.id' = 'smoke-echo',
            'scan.startup.mode' = 'earliest-offset',
            'format' = 'json'
        )""",
        f"""CREATE TABLE obs_out (
            station_id STRING,
            `stream` STRING,
            ts BIGINT,
            val DOUBLE
        ) WITH (
            'connector' = 'kafka',
            'topic' = 'smoke-obs-out',
            'properties.bootstrap.servers' = '{KAFKA}',
            'format' = 'json'
        )""",
        "INSERT INTO obs_out SELECT station_id, `stream`, ts, val FROM obs_in",
    ])

    # 2. MiniBatch + Rank + GroupAggregate + LEFT JOIN -> CouchDB sink (buoys_latest shape).
    join_job = submit_pipeline("buoys_latest_smoke", [
        "SET 'table.exec.mini-batch.enabled' = 'true'",
        "SET 'table.exec.mini-batch.allow-latency' = '1 s'",
        "SET 'table.exec.mini-batch.size' = '100'",
        f"""CREATE TABLE obs_src (
            station_id STRING,
            `stream` STRING,
            ts BIGINT,
            val DOUBLE
        ) WITH (
            'connector' = 'kafka',
            'topic' = 'smoke-obs',
            'properties.bootstrap.servers' = '{KAFKA}',
            'properties.group.id' = 'smoke-latest',
            'scan.startup.mode' = 'earliest-offset',
            'format' = 'json'
        )""",
        f"""CREATE TABLE stations_src (
            station_id STRING,
            name STRING,
            ts BIGINT
        ) WITH (
            'connector' = 'kafka',
            'topic' = 'smoke-stations',
            'properties.bootstrap.servers' = '{KAFKA}',
            'properties.group.id' = 'smoke-latest-stations',
            'scan.startup.mode' = 'earliest-offset',
            'format' = 'json'
        )""",
        f"""CREATE TABLE latest_sink (
            doc STRING,
            kafka_key STRING
        ) WITH (
            'connector' = 'couchdb',
            'url' = '{COUCH}',
            'db' = 'smoke-latest',
            'username' = '{COUCH_USER}',
            'password' = '{COUCH_PASS}',
            'id.mode' = 'kafka_key',
            'sink.delete-mode' = 'ignore',
            'sink.batch.size' = '5'
        )""",
        """INSERT INTO latest_sink
        WITH latest_obs AS (
            SELECT station_id, `stream`, ts, val FROM (
                SELECT station_id, `stream`, ts, val,
                       ROW_NUMBER() OVER (PARTITION BY station_id, `stream` ORDER BY ts DESC) AS rn
                FROM obs_src
            ) WHERE rn = 1
        ),
        agg_obs AS (
            SELECT station_id, COUNT(*) AS stream_count, MAX(ts) AS newest_ts
            FROM latest_obs
            GROUP BY station_id
        ),
        latest_station AS (
            SELECT station_id, name FROM (
                SELECT station_id, name,
                       ROW_NUMBER() OVER (PARTITION BY station_id ORDER BY ts DESC) AS rn
                FROM stations_src
            ) WHERE rn = 1
        )
        SELECT
            JSON_OBJECT(
                'station_id' VALUE a.station_id,
                'name' VALUE COALESCE(s.name, a.station_id),
                'stream_count' VALUE a.stream_count,
                'newest_ts' VALUE a.newest_ts
            ) AS doc,
            CONCAT('latest:', a.station_id) AS kafka_key
        FROM agg_obs a
        LEFT JOIN latest_station s ON a.station_id = s.station_id""",
    ])

    jobs = {"kafka_echo": kafka_job, "buoys_latest_smoke": join_job}
    deadline = time.time() + 90
    while time.time() < deadline:
        all_ok = True
        for label, jid in jobs.items():
            ov = req("GET", f"{FLINK}/jobs/{jid}")
            state = ov.get("state")
            ck = req("GET", f"{FLINK}/jobs/{jid}/checkpoints").get("counts") or {}
            exc = req("GET", f"{FLINK}/jobs/{jid}/exceptions")
            root_exc = exc.get("root-exception")
            completed = ck.get("completed", 0)
            failed = ck.get("failed", 0)
            print(f"  {label}: state={state} checkpoints={completed} failed={failed}")
            if root_exc:
                raise SystemExit(f"{label} threw exception:\n{root_exc}")
            if state != "RUNNING" or completed < 2 or failed > 0:
                all_ok = False
        if all_ok:
            # Verify CouchDB actually received documents from the join job.
            import base64
            auth = base64.b64encode(f"{COUCH_USER}:{COUCH_PASS}".encode()).decode()
            db_info = req("GET", f"{COUCH_HOST}/smoke-latest",
                          headers={"Authorization": f"Basic {auth}"})
            print(f"CouchDB smoke-latest doc_count={db_info.get('doc_count')}")
            if (db_info.get("doc_count") or 0) < 2:
                all_ok = False
        if all_ok:
            print("FLINK SMOKE TEST PASSED")
            return
        time.sleep(5)

    for label, jid in jobs.items():
        try:
            print(f"=== {label} exceptions ===")
            print(json.dumps(req("GET", f"{FLINK}/jobs/{jid}/exceptions"), indent=2))
        except Exception as e:
            print(f"Could not read exceptions for {label}: {e}")
    raise SystemExit("Flink smoke test timed out before completing >=2 checkpoints cleanly")


if __name__ == "__main__":
    main()
