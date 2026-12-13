#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Activa un objetivo en modo 3/s usando secretos del repositorio.

No imprime nombres, tokens ni la URL base.
"""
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
IDX = int(os.environ.get("TARGET_INDEX", "0"))
TRAIN = os.environ.get("TRAIN", "no")
UA = "rate-controller/1.0"

if not BASE or not C or not TARGETS:
    print(f"worker {IDX}: missing config")
    sys.exit(1)

target = TARGETS[IDX % len(TARGETS)]
name = target["name"]
token = target.get("token", "")
password = target.get("password", "")


def call(path, method="GET", body=None):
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
    except Exception:
        return 0, {}


def main():
    global token
    if password:
        fresh = ""
        for intento in range(3):
            st_l, body_l = call("login", "POST", {"name": name, "password": password})
            if st_l == 200 and body_l.get("token"):
                fresh = body_l["token"]
                break
            if st_l == 429:
                time.sleep(5)
                continue
            break
        if fresh:
            token = fresh
        elif not token:
            print(f"worker {IDX}: login fail")
            return 1
    elif not token:
        print(f"worker {IDX}: no credential")
        return 1
    v = hashlib.sha256(("comm-v1:" + name).encode("utf-8")).hexdigest()[:24]
    qs = "?c=" + urllib.parse.quote(C) + "&v=" + urllib.parse.quote(v)
    st, body = call("comm" + qs)
    rows = body.get("rows", []) if isinstance(body, dict) else []
    present = any(str(r.get("name", "")).lower() == name.lower() for r in rows)
    if present:
        st_r, _ = call("comm/remove", "POST", {"c": C, "v": v, "name": name})
        if st_r != 200:
            st_g, body = call("comm" + qs)
            row = next((r for r in (body.get("rows") or []) if str(r.get("name", "")).lower() == name.lower()), None)
            if row and int(row.get("rate") or 0) >= 3:
                print(f"worker {IDX}: ok rate=3")
                return 0
            print(f"worker {IDX}: remove {st_r}")
            return 1
        v = hashlib.sha256(("comm-v2:" + name + ":" + str(time.time())).encode("utf-8")).hexdigest()[:24]
        qs = "?c=" + urllib.parse.quote(C) + "&v=" + urllib.parse.quote(v)
    st_a, _ = call("comm/add", "POST", {"c": C, "v": v, "name": name})
    if st_a != 200:
        print(f"worker {IDX}: add {st_a}")
        return 1
    st_s, _ = call("comm/speed", "POST", {"c": C, "v": v, "name": name, "rate": 3})
    if st_s != 200:
        print(f"worker {IDX}: speed {st_s}")
        return 1
    st_g, body = call("comm" + qs)
    row = next((r for r in (body.get("rows") or []) if str(r.get("name", "")).lower() == name.lower()), None)
    if not row or int(row.get("rate") or 0) <= 0:
        print(f"worker {IDX}: check {st_g}")
        return 1
    if TRAIN == "si":
        trained = False
        for intento in range(8):
            st_r, body_r = call("comm" + qs)
            rows_r = body_r.get("rows", []) if isinstance(body_r, dict) else []
            row_r = next((r for r in rows_r if str(r.get("name", "")).lower() == name.lower()), None)
            if row_r and row_r.get("trainedToday"):
                print(f"worker {IDX}: train already")
                trained = True
                break
            auto = int(row_r.get("auto") or 0) if row_r else 0
            if auto > 0:
                st_t, body_t = call("comm/train", "POST", {"c": C, "v": v, "name": name})
                if st_t == 200:
                    print(f"worker {IDX}: train ok xp={body_t.get('xp')}")
                    trained = True
                    break
            time.sleep(10)
        if not trained:
            print(f"worker {IDX}: train skip")
    print(f"worker {IDX}: ok rate=3")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
