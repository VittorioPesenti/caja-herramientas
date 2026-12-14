#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vigila el evento global "Entrenar a todos" para el maestro configurado.

Si el evento está abierto, llama a /api/train una vez. No imprime nombres
ni tokens.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = os.environ.get("BASE_URL", "").rstrip("/") + "/"
TARGETS = json.loads(os.environ.get("TARGETS_JSON", "[]"))
IDX = int(os.environ.get("MASTER_INDEX", "-1"))
UA = "train-event/1.0"

if not BASE or not TARGETS or IDX < 0 or IDX >= len(TARGETS):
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
    st, dojo = call("dojo/" + name, token=token)
    brute = dojo.get("brute") or {}
    open_now = bool(brute.get("trainOpen"))
    print(f"trainOpen={open_now}")
    if not open_now:
        return 0
    st_t, body_t = call("train", "POST", {"name": name}, token)
    print(f"train status={st_t} xp={body_t.get('xp')}")
    return 0 if st_t == 200 else 2


if __name__ == "__main__":
    raise SystemExit(main())
