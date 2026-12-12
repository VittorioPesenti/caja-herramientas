#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cliente HTTP mínimo para plantillas de workers.

No contiene endpoints reales. Configurar BASE_URL y API_TOKEN.
"""
import json
import os
import urllib.error
import urllib.request

BASE_URL = os.environ.get("BASE_URL", "https://example.invalid/api/")
API_TOKEN = os.environ.get("API_TOKEN", "")
UA = "automation-template/1.0"


def call(path, method="GET", body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE_URL.rstrip("/") + "/" + path.lstrip("/"), data=data, method=method)
    req.add_header("Accept", "application/json")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", UA)
    if API_TOKEN:
        req.add_header("Authorization", "Bearer " + API_TOKEN)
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
