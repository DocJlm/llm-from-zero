"""Embed already checked arrays into the static viewer; contains no scheduler."""
import json


def render(report, template):
    if not all(case["status"] == "complete" and all(c["status"] == "passed" for c in case["checks"])
               for case in report["cases"]):
        raise ValueError("Only completed, checked cases may be displayed")
    payload = {"schema": "lab75-viewer-v1", "fixture": report["fixture"],
               "sources": report["sources"], "cases": report["cases"],
               "meaning": "Four saved simulations; no measured hardware time, model execution or browser simulation."}
    text = json.dumps(payload, ensure_ascii=False, allow_nan=False)
    text = text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    page = template.decode("utf-8")
    marker = "__LAB75_SAVED_JSON__"
    if page.count(marker) != 1:
        raise ValueError("Viewer must contain exactly one saved-data marker")
    return page.replace(marker, text).encode("utf-8")
