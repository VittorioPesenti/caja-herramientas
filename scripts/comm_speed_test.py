#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prueba cambiar el rate de comunidad de un objetivo (v1) por encima de 3."""
import hashlib
import json
import os
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("BASE_URL", "").rstrip("/") + "/"
C = os.environ.get("COMM_C", "")
TARGETS = json.loads(os.environ.get("TARGETS_JSON", "[]"))
IDX = int(os.environ.get("TARGET_INDEX", "-1"))
RATE = int(os.environ.get("RATE", "5"))
UA = "comm-speed-test/1.0"

if not BASE or not C or IDX < 0 or IDX >= len(TARGETS) or not TARGETS:
    print("missing config")
    raise SystemExit(1)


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
    v = hashlib.sha256(("comm-v1:" + name).encode("utf-8")).hexdigest()[:24]
    st, body = call("comm/speed", "POST", {"c": C, "v": v, "name": name, "rate": RATE}, token)
    print(f"speed status={st} error={body.get('error')}")
    qs = "?c=" + urllib.parse.quote(C) + "&v=" + urllib.parse.quote(v)
    st2, body2 = call("comm" + qs, token=token)
    rows = body2.get("rows", []) if isinstance(body2, dict) else []
    row = next((r for r in rows if str(r.get("name", "")).lower() == name.lower()), None)
    print(f"row status={st2} present={row is not None} rate={row.get('rate') if row else None} auto={row.get('auto') if row else None}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
