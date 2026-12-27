#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Agrega sesiones extra de comunidad a un objetivo para probar stacking."""
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("BASE_URL", "").rstrip("/") + "/"
C = os.environ.get("COMM_C", "")
TARGETS = json.loads(os.environ.get("TARGETS_JSON", "[]"))
IDX = int(os.environ.get("TARGET_INDEX", "-1"))
N = int(os.environ.get("EXTRA_SESSIONS", "2"))
UA = "comm-stack/1.0"

if not BASE or not C or IDX < 0 or IDX >= len(TARGETS) or not TARGETS:
    print("missing config")
    sys.exit(1)


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path.lstrip("/"), data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    req.add_header("User-Agent", UA)
    if token:
        req.add_header("X-Token", token)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"error": str(e)}


def main():
    t = TARGETS[IDX]
    name = t.get("name", "")
    token = t.get("token", "")
    password = t.get("password", "")
    if password:
        st_l, body_l = call("login", "POST", {"name": name, "password": password})
        if st_l == 200 and body_l.get("token"):
            token = body_l["token"]
    if not token:
        print("no credential")
        return 1
    ok = 0
    for i in range(N):
        v = hashlib.sha256(f"stack-v1:{name}:{i}".encode("utf-8")).hexdigest()[:24]
        st_a, body_a = call("comm/add", "POST", {"c": C, "v": v, "name": name}, token)
        st_s, body_s = call("comm/speed", "POST", {"c": C, "v": v, "name": name, "rate": 3}, token)
        print(f"session {i}: add={st_a} speed={st_s}", flush=True)
        if st_a == 200 and st_s == 200:
            ok += 1
        time.sleep(0.5)
    print(f"result {ok}/{N}")
    return 0 if ok == N else 2


if __name__ == "__main__":
    raise SystemExit(main())
