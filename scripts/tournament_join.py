#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inscribe en el torneo a todos los objetivos, salvo los excluidos por hash.

No imprime nombres, tokens ni contraseñas. Los nombres reales viven en el
secreto TARGETS_JSON; las exclusiones, como SHA-256 en otro secreto.
"""
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = os.environ.get("BASE_URL", "").rstrip("/") + "/"
TARGETS = json.loads(os.environ.get("TARGETS_JSON", "[]"))
_EXTRA = json.loads(os.environ.get("EXTRA_TARGETS_JSON", "[]") or "[]")
_seen = {t.get("name") for t in TARGETS}
for _t in _EXTRA:
    if _t.get("name") and _t["name"] not in _seen:
        TARGETS.append(_t)
        _seen.add(_t["name"])
RAW_EXCLUDE = os.environ.get("EXCLUDE_HASHES", "")
EXCLUDE = {x.strip().lower() for x in RAW_EXCLUDE.split(",") if x.strip()}
UA = "tournament-worker/1.0"

if not BASE or not TARGETS:
    print("missing config")
    sys.exit(1)
# Fail closed: sin las 3 exclusiones cargadas, no se inscribe a nadie.
if len(EXCLUDE) < 3:
    print("missing exclusion hashes; abort")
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


def login(name, password):
    st, body = call("login", "POST", {"name": name, "password": password})
    return body.get("token", "") if st == 200 else ""


def join_one(t):
    name = t.get("name", "")
    if not name:
        return "skip"
    h = hashlib.sha256(name.encode("utf-8")).hexdigest()
    if h in EXCLUDE:
        return "excluded"
    token = t.get("token", "")
    password = t.get("password", "")
    if password:
        fresh = ""
        for intento in range(3):
            fresh = login(name, password)
            if fresh:
                break
            time.sleep(3)
        if fresh:
            token = fresh
    if not token:
        return "no-cred"
    st, body = call("tournament/join", "POST", {"name": name}, token)
    if st == 429:
        time.sleep(6)
        st, body = call("tournament/join", "POST", {"name": name}, token)
    if st == 200:
        return "ok"
    err = str(body.get("error", "")).lower()
    if "ya" in err or "inscript" in err:
        return "already"
    if st in (401, 403) and password:
        token = login(name, password)
        if token:
            st2, body2 = call("tournament/join", "POST", {"name": name}, token)
            if st2 == 200:
                return "ok"
            if "ya" in str(body2.get("error", "")).lower():
                return "already"
    if st == 429:
        return "rate-limit"
    st_c, body_c = call("tournament/" + name)
    if st_c == 200 and body_c.get("registered"):
        return "already"
    return f"fail-{st}"


def main():
    counts = {}
    for i, t in enumerate(TARGETS):
        r = join_one(t)
        counts[r] = counts.get(r, 0) + 1
        if i % 10 == 0:
            print(f"progress {i}/{len(TARGETS)}", flush=True)
        if r == "rate-limit":
            time.sleep(5)
        else:
            time.sleep(0.35)
    print("result", json.dumps(counts, sort_keys=True))

    expected = len(TARGETS) - counts.get("excluded", 0)
    missing = 0
    for t in TARGETS:
        name = t.get("name", "")
        if not name:
            continue
        if hashlib.sha256(name.encode("utf-8")).hexdigest() in EXCLUDE:
            continue
        st, body = call("tournament/" + name)
        if st != 200 or not body.get("registered"):
            missing += 1
    excluded_registered = 0
    for t in TARGETS:
        name = t.get("name", "")
        if not name:
            continue
        if hashlib.sha256(name.encode("utf-8")).hexdigest() not in EXCLUDE:
            continue
        st, body = call("tournament/" + name)
        if st == 200 and body.get("registered"):
            excluded_registered += 1

    print(f"verified {expected - missing}/{expected}")
    print(f"excluded_registered {excluded_registered}")
    if excluded_registered:
        return 3
    return 0 if missing == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
