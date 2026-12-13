#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Entrena (comm/train) solo los objetivos seleccionados por hash.

No imprime nombres, tokens ni la clave de comunidad. Los hashes se pasan
como entrada del workflow; el nombre real solo vive en el secreto.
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
RAW = os.environ.get("HASHES", "").strip()
WANT = None if RAW.upper() == "ALL" else {x.strip().lower() for x in RAW.split(",") if x.strip()}
UA = "train-worker/1.0"

if not BASE or not C or not TARGETS or (WANT is not None and not WANT):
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
    matched = []
    for i, t in enumerate(TARGETS):
        name = t.get("name", "")
        if not name:
            continue
        if WANT is None:
            matched.append((i, t))
            continue
        h = hashlib.sha256(name.encode("utf-8")).hexdigest()
        if h in WANT:
            matched.append((i, t))
    print(f"targets={len(TARGETS)} selected={len(matched)}")
    if not matched:
        print("no match")
        return 1

    ok = 0
    skipped = 0
    for i, t in matched:
        name = t["name"]
        token = t.get("token", "")
        password = t.get("password", "")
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
        if not token:
            print(f"[{i}] no credential")
            continue
        v = hashlib.sha256(("comm-v1:" + name).encode("utf-8")).hexdigest()[:24]
        qs = "?c=" + urllib.parse.quote(C) + "&v=" + urllib.parse.quote(v)
        st, body = call("comm" + qs)
        rows = body.get("rows", []) if isinstance(body, dict) else []
        row = next((r for r in rows if str(r.get("name", "")).lower() == name.lower()), None)
        if st != 200 or row is None:
            print(f"[{i}] skip (not in community, {st})")
            skipped += 1
            continue
        if row.get("trainedToday"):
            print(f"[{i}] already trained")
            ok += 1
            continue
        if int(row.get("auto") or 0) <= 0:
            print(f"[{i}] skip (no pupils yet)")
            skipped += 1
            continue
        st_t, body_t = call("comm/train", "POST", {"c": C, "v": v, "name": name}, token)
        if st_t == 200:
            print(f"[{i}] trained xp={body_t.get('xp')}")
            ok += 1
        else:
            print(f"[{i}] train failed {st_t}")
        time.sleep(1.0)

    print(f"result {ok}/{len(matched)} trained, {skipped} skipped")
    return 0 if ok + skipped == len(matched) else 2


if __name__ == "__main__":
    raise SystemExit(main())
