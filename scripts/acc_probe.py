#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sonda de /api/acc y variantes de C. No imprime secretos."""
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("BASE_URL", "").rstrip("/") + "/"
C = os.environ.get("COMM_C", "")
TARGETS = json.loads(os.environ.get("TARGETS_JSON", "[]"))
IDX = int(os.environ.get("TARGET_INDEX", "-1"))
UA = "acc-probe/1.0"
if not BASE or not C or IDX < 0 or IDX >= len(TARGETS):
    print("missing config")
    raise SystemExit(1)
T = TARGETS[IDX]
NAME = T.get("name", "")
TOKEN = T.get("token", "")
PASSWORD = T.get("password", "")


def call(path, method="GET", body=None, token=None, extra_headers=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path.lstrip("/"), data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    req.add_header("User-Agent", UA)
    if token:
        req.add_header("X-Token", token)
    for k, v in (extra_headers or {}).items():
        req.add_header(k, v)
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


def safe(j):
    if not isinstance(j, dict):
        return ""
    err = str(j.get("error") or "")
    for s in (C, NAME, TOKEN, PASSWORD):
        if s:
            err = err.replace(s, "<x>")
    return err[:120]


def desc(st, j):
    if not isinstance(j, dict):
        return f"status={st}"
    keys = sorted(j.keys())
    return f"status={st} keys={keys[:15]} err={safe(j)}"


def main():
    global TOKEN
    if PASSWORD:
        for _ in range(3):
            st, j = call("login", "POST", {"name": NAME, "password": PASSWORD})
            if st == 200 and j.get("token"):
                TOKEN = j["token"]
                break
            time.sleep(3)
    if not TOKEN:
        print("no credential")
        return 1
    st, j = call("brute/" + urllib.parse.quote(NAME))
    bid = (j.get("brute") or {}).get("id") if isinstance(j, dict) else None
    v1 = hashlib.sha256(("comm-v1:" + NAME).encode("utf-8")).hexdigest()[:24]

    print("== /api/acc con candidatos ==")
    cánds = [("C", C), ("v1", v1), ("token", TOKEN)]
    if bid is not None:
        cánds.append(("id", str(bid)))
    for label, t in cánds:
        st, j = call("acc?t=" + urllib.parse.quote(t))
        print(label, desc(st, j))
    st, j = call("acc")
    print("sin_t", desc(st, j))
    st, j = call("acc", token=TOKEN)
    print("X-Token", desc(st, j))
    st, j = call("acc", extra_headers={"Authorization": "Bearer " + TOKEN})
    print("Bearer", desc(st, j))

    print("== variantes de C en /api/comm ==")
    variants = [
        ("C", C),
        ("upper", C.upper()),
        ("space_r", C + " "),
        ("space_l", " " + C),
        ("suffix0", C + "0"),
        ("corta", C[:-1]),
    ]
    for label, cv in variants:
        st, j = call("comm?c=" + urllib.parse.quote(cv) + "&v=" + urllib.parse.quote(v1))
        rows = (j.get("rows") or []) if isinstance(j, dict) else []
        print(label, "status", st, "rows", len(rows), "max", j.get("max") if isinstance(j, dict) else None,
              "err", safe(j))

    print("== GET comunidad con v1: campos ==")
    st, j = call("comm?c=" + urllib.parse.quote(C) + "&v=" + urllib.parse.quote(v1))
    if isinstance(j, dict):
        for k in ("every", "fast", "full", "idleHours", "max", "train"):
            print(k, j.get(k))
    print("DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
