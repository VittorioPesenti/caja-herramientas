#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sonda: fila duplicada en otro v, auto/trainedToday y evolución. Sin secretos."""
import hashlib
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("BASE_URL", "").rstrip("/") + "/"
C = os.environ.get("COMM_C", "")
TARGETS = json.loads(os.environ.get("TARGETS_JSON", "[]"))
IDX = int(os.environ.get("TARGET_INDEX", "-1"))
UA = "dup-probe/1.0"
if not BASE or not C or IDX < 0 or IDX >= len(TARGETS):
    print("missing config")
    raise SystemExit(1)
T = TARGETS[IDX]
NAME = T.get("name", "")
TOKEN = T.get("token", "")
PASSWORD = T.get("password", "")


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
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


def safe_err(j):
    if not isinstance(j, dict):
        return ""
    err = str(j.get("error") or "")
    for s in (C, NAME, TOKEN, PASSWORD):
        if s:
            err = err.replace(s, "<x>")
    return err[:120]


def brute_state():
    st, j = call("brute/" + urllib.parse.quote(NAME))
    b = (j.get("brute") or {}) if isinstance(j, dict) else {}
    return {k: b.get(k) for k in ("level", "xp", "xpNeeded", "fakePupils", "pupilCount")}


def row_info(v):
    st, j = call("comm?c=" + urllib.parse.quote(C) + "&v=" + urllib.parse.quote(v))
    rows = (j.get("rows") or []) if isinstance(j, dict) else []
    r = next((x for x in rows if isinstance(x, dict) and str(x.get("name", "")).lower() == NAME.lower()), None)
    info = None
    if r:
        info = {k: val for k, val in r.items() if k != "name"}
    return st, j.get("max") if isinstance(j, dict) else None, j.get("full") if isinstance(j, dict) else None, len(rows), info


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
    v1 = hashlib.sha256(("comm-v1:" + NAME).encode("utf-8")).hexdigest()[:24]
    vx = secrets.token_hex(12)
    print("state0", brute_state())
    st, mx, full, n, info = row_info(v1)
    print("v1", "status", st, "rows", n, "max", mx, "full", full)
    if info:
        print("v1 row", {k: v for k, v in info.items() if k in ("rate", "auto", "trainedToday", "every", "level")})
    else:
        print("v1 row missing")
    sta, ja = call("comm/add", "POST", {"c": C, "v": vx, "name": NAME}, TOKEN)
    sts, js = call("comm/speed", "POST", {"c": C, "v": vx, "name": NAME, "rate": 3}, TOKEN)
    print("add", sta, "speed", sts, safe_err(ja) or safe_err(js))
    st, mx, full, n, info_x = row_info(vx)
    print("vx row", {k: v for k, v in (info_x or {}).items() if k in ("rate", "auto", "trainedToday", "every", "level")})
    a0 = (info or {}).get("auto")
    x0 = (info_x or {}).get("auto")
    s0 = brute_state().get("fakePupils")
    time.sleep(20)
    st, mx, full, n, info = row_info(v1)
    st2, mx2, full2, n2, info_x = row_info(vx)
    s1 = brute_state().get("fakePupils")
    a1 = (info or {}).get("auto")
    x1 = (info_x or {}).get("auto")
    print("after20 fake", s0, s1, "delta", (s1 - s0) if None not in (s0, s1) else None)
    print("after20 v1 auto", a0, a1, "delta", (a1 - a0) if None not in (a0, a1) else None)
    print("after20 vx auto", x0, x1, "delta", (x1 - x0) if None not in (x0, x1) else None)
    print("after20 v1 trainedToday", (info or {}).get("trainedToday"), "vx trainedToday", (info_x or {}).get("trainedToday"))
    strm, jrm = call("comm/remove", "POST", {"c": C, "v": vx, "name": NAME}, TOKEN)
    print("remove", strm, safe_err(jrm))
    st, mx, full, n, info = row_info(v1)
    print("final v1 rows", n, "rate", (info or {}).get("rate"))
    print("state1", brute_state())
    print("DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
