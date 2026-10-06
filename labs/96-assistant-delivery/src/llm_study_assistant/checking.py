"""Mechanical acceptance is separate from a person's semantic judgment."""

from .jsonio import AppError, digest, loads, new_id, obj, require, sha, utc_us, verify_seal
from .resources import validate
from .transport_protocol import extension_limits
from .retrieval import extract, index_digest, verify_document


def source_visibility(packet, documents, policy):
    current = {d["doc_id"]: d for d in documents}
    historical = False
    for evidence in packet["evidence"]:
        if (evidence["collection_id"] not in policy["allowed_collections"] or
                evidence["doc_id"] in policy["denied_documents"]):
            return "redacted"
        now = current.get(evidence["doc_id"])
        if now is None or now["revision"] != evidence["revision"]:
            historical = True
        elif now["text_sha256"] != evidence["document_text_sha256"]:
            raise AppError("record_digest")
    return "historical" if historical else "current"


def verify_packet(packet, original_documents):
    validate(packet, "Packet", "record_schema")
    verify_seal(packet, "packet_sha256")
    require(digest(packet["messages"]) == packet["messages_sha256"], "packet_binding")
    from .jsonio import canonical
    require(len(canonical(packet["messages"])) == packet["message_bytes"], "packet_binding")
    originals = {(d["doc_id"], d["revision"]): d for d in original_documents}
    seen = set()
    for evidence in packet["evidence"]:
        require(evidence["evidence_id"] not in seen, "packet_binding")
        seen.add(evidence["evidence_id"])
        document = originals.get((evidence["doc_id"], evidence["revision"]))
        require(document is not None, "source_missing")
        verify_document(document)
        require(document["collection_id"] == evidence["collection_id"] and
                document["text_sha256"] == evidence["document_text_sha256"] and
                0 <= evidence["start"] < evidence["end"] <= len(document["text"]) and
                document["text"][evidence["start"]:evidence["end"]] == evidence["text"] and
                sha(evidence["text"].encode("utf-8")) == evidence["text_sha256"], "packet_binding")
    require(sum(len(e["text"].encode("utf-8")) for e in packet["evidence"]) ==
            packet["material_bytes"], "packet_binding")


def check_candidate(raw, artifact, packet, attempt, originals, current, policy, config,
                    backend_error=None, source_raw=None):
    layers = [dict(layer=name, status="not_run", code="previous_layer_failed", detail="")
              for name in ("backend", "parse", "schema", "binding", "citations", "current_sources")]
    locations, answer = [], None
    check = obj("check", check_id=new_id("check"), attempt_id=attempt["attempt_id"],
                packet_id=packet["packet_id"], candidate_artifact_id=artifact["artifact_id"],
                candidate_sha256=sha(raw), mechanical_pass=False, layers=layers,
                quote_locations=locations, checked_policy_sha256=digest(policy),
                checked_index_sha256=index_digest(
                    [d for d in current if d["collection_id"] in attempt["request"]["collections"]
                     and d["collection_id"] in policy["allowed_collections"]
                     and d["doc_id"] not in policy["denied_documents"]], config),
                created_at_us=utc_us())
    for layer in layers:
        try:
            if layer["layer"] == "backend":
                require(backend_error is None, backend_error or "backend_failed")
                original = raw if source_raw is None else source_raw
                require(artifact["complete"] and artifact["sha256"] == sha(original) and
                        artifact["byte_count"] == len(original), "raw_digest")
            elif layer["layer"] == "parse":
                cap = extension_limits()["extract_candidate_bytes"] if attempt["request"]["mode"] == "extract" else 16384
                answer = loads(raw, cap=cap)
            elif layer["layer"] == "schema":
                validate(answer, "Answer" if attempt["request"]["mode"] == "extract" else
                         "ModelAnswer", "candidate_schema")
            elif layer["layer"] == "binding":
                verify_packet(packet, originals)
                require(packet["attempt_id"] == attempt["attempt_id"] and
                        packet["owner_id"] == attempt["owner_id"] and
                        packet["task_id"] == attempt["task_id"] and
                        artifact["attempt_id"] == attempt["attempt_id"], "packet_binding")
                if attempt["request"]["mode"] == "extract":
                    require(answer == extract(packet), "extract_binding")
            elif layer["layer"] == "citations":
                issued = {e["evidence_id"]: e for e in packet["evidence"]}
                for ci, claim in enumerate(answer["claims"]):
                    for qi, citation in enumerate(claim["citations"]):
                        evidence = issued.get(citation["evidence_id"])
                        require(evidence is not None, "citation_evidence_missing")
                        at = evidence["text"].find(citation["quote"])
                        require(at >= 0, "citation_quote_missing")
                        while at >= 0:
                            locations.append(dict(claim_index=ci, citation_index=qi,
                                                  evidence_id=evidence["evidence_id"],
                                                  start=evidence["start"] + at,
                                                  end=evidence["start"] + at + len(citation["quote"])))
                            at = evidence["text"].find(citation["quote"], at + 1)
            else:
                visibility = source_visibility(packet, current, policy)
                require(visibility != "redacted", "source_forbidden")
                require(visibility != "historical", "source_stale")
        except AppError as exc:
            layer.update(status="rejected", code=exc.code, detail=exc.message[:512])
            return validate(check, "Check", "record_schema"), None
        layer.update(status="passed", code=None)
    check["mechanical_pass"] = True
    return validate(check, "Check", "record_schema"), answer
