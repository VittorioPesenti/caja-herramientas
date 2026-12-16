#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Consulta capacidad de la comunidad sin imprimir nombres ni claves."""
import hashlib
import json
import os
import urllib.parse
import urllib.request

BASE = os.environ.get("BASE_URL", "").rstrip("/") + "/"
C = os.environ.get("COMM_C", "")
TARGETS = json.loads(os.environ.get("TARGETS_JSON", "[]"))

if not BASE or not C or not TARGETS:
    raise SystemExit("missing config")


def get(path):
    req = urllib.request.Request(BASE + path, headers={"Accept": "application/json", "User-Agent": "capacity/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except Exception as e:
        return 0, {"error": str(e)}


name = TARGETS[0]["name"]
v = hashlib.sha256(("comm-v1:" + name).encode()).hexdigest()[:24]
for label, path in [
    ("with_v", "comm?c=" + urllib.parse.quote(C) + "&v=" + urllib.parse.quote(v)),
    ("without_v", "comm?c=" + urllib.parse.quote(C)),
]:
    st, body = get(path)
    rows = body.get("rows", []) if isinstance(body, dict) else []
    print(label, "status", st, "rows", len(rows), "max", body.get("max"), "full", body.get("full"))
