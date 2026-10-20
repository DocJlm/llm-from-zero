"""Input policies see hits and allowed chunks only, never evaluation references."""
from common_v1 import require


def select_units(hits, allowed_chunks, policy, budget):
    require(policy in ("atomic", "adjacent"), "unknown policy")
    by_doc = {}
    for chunk in allowed_chunks:
        by_doc.setdefault((chunk["doc_id"], chunk["revision"]), []).append(chunk)
    for chunks in by_doc.values():
        chunks.sort(key=lambda c: c["chunk_index"])
    retained, seen, decisions, used, stopped = [], set(), [], 0, False
    for hit in hits:
        target = hit["evidence"]
        candidates = by_doc[(target["doc_id"], target["revision"])]
        unit = [c for c in candidates
                if c["evidence_id"] == target["evidence_id"] or
                (policy == "adjacent" and abs(c["chunk_index"] - target["chunk_index"]) == 1)]
        require(any(c["evidence_id"] == target["evidence_id"] for c in unit), "hit absent")
        fresh = [c for c in unit if c["evidence_id"] not in seen]
        size = sum(len(c["text"].encode("utf-8")) for c in fresh)
        limits = []
        if len(retained) + len(fresh) > budget["max_items"]:
            limits.append("max_items")
        if used + size > budget["max_text_utf8"]:
            limits.append("max_text_utf8")
        if stopped:
            status = "after_budget_cut"
        elif not fresh:
            status = "duplicate"
        elif limits:
            status, stopped = "budget_exceeded", True
        else:
            status = "retained"
            retained.extend(fresh)
            seen.update(c["evidence_id"] for c in fresh)
            used += size
        decisions.append({"rank": hit["rank"], "hit": target["evidence_id"],
                          "unit": [c["evidence_id"] for c in unit],
                          "fresh": [c["evidence_id"] for c in fresh],
                          "fresh_text_utf8": size, "status": status,
                          "limits": limits if status == "budget_exceeded" else []})
    return {"evidence": retained, "decisions": decisions,
            "usage": {"items": len(retained), "text_utf8": used}}
