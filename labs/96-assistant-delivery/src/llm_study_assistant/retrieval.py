"""Original text offsets, scope-first lexical retrieval and bounded packets."""

import math
import re
from collections import Counter

from .jsonio import canonical, digest, new_id, obj, require, seal, sha, utc_us, verify_seal
from .resources import validate


RECORD_FIELDS = ("doc_id", "collection_id", "revision", "title", "text_sha256", "course_path")


def record_identity(document):
    return {key: document[key] for key in RECORD_FIELDS}


def make_document(source, revision, source_kind):
    validate(source, "DocumentInput")
    raw = source["text"].encode("utf-8")
    require(len(raw) <= 65536, "document_bytes")
    value = obj("document_revision", **source, revision=revision,
                text_bytes=len(raw), text_sha256=sha(raw), source_kind=source_kind,
                created_at_us=utc_us())
    value["record_sha256"] = digest(record_identity(value))
    return validate(value, "DocumentRevision", "record_schema")


def verify_document(document):
    validate(document, "DocumentRevision", "record_schema")
    raw = document["text"].encode("utf-8")
    require(len(raw) == document["text_bytes"] and sha(raw) == document["text_sha256"],
            "record_digest")
    require(digest(record_identity(document)) == document["record_sha256"], "record_digest")


def index_digest(documents, config):
    return digest(dict(documents=[record_identity(d) for d in
                                  sorted(documents, key=lambda d: d["doc_id"])],
                       chunker=config["chunker"], analyzer=config["analyzer"],
                       scoring=config["scoring"]))


def allowed_documents(documents, policy, collections):
    require(set(collections) <= set(policy["allowed_collections"]), "collection_scope")
    return [d for d in documents if d["collection_id"] in collections
            and d["doc_id"] not in policy["denied_documents"]]


def chunks(document, max_codepoints=600):
    text = document["text"]
    start = number = 0
    for paragraph in text.split("\n\n"):
        for relative in range(0, len(paragraph), max_codepoints):
            left = start + relative
            right = min(left + max_codepoints, start + len(paragraph))
            piece = text[left:right]
            yield dict(evidence_id=f"{document['doc_id']}:r{document['revision']}:c{number}",
                       doc_id=document["doc_id"], collection_id=document["collection_id"],
                       revision=document["revision"], chunk_index=number,
                       start=left, end=right, text=piece, text_sha256=sha(piece.encode("utf-8")),
                       document_text_sha256=document["text_sha256"])
            number += 1
        start += len(paragraph) + 2


class Analyzer:
    def __init__(self, config):
        self.words = sorted(config["lexicon"], key=lambda w: (-len(w), w))
        self.word = re.compile(config["ascii_word"])
        self.number = re.compile(config["ascii_number"])
        self.low, self.high = config["han_range"]

    def __call__(self, text):
        result = []
        position = 0
        while position < len(text):
            char = text[position]
            if self.low <= ord(char) <= self.high:
                token = next((word for word in self.words if text.startswith(word, position)), char)
                result.append(token)
                position += len(token)
            else:
                match = self.word.match(text, position) or self.number.match(text, position)
                if match:
                    result.append(match[0].lower())
                    position = match.end()
                else:
                    position += 1
        return result


def retrieve(request, documents, policy, config, attempt_id, checkpoint=lambda: None):
    validate(request, "AskRequest")
    selected = allowed_documents(documents, policy, request["collections"])
    analyze = Analyzer(config["analyzer"])
    pieces, indexed = [], []
    for document in selected:
        checkpoint()
        verify_document(document)
        for evidence in chunks(document, config["chunker"]["max_codepoints"]):
            checkpoint()
            pieces.append(evidence)
            tokens = analyze(evidence["text"])
            if tokens:
                indexed.append((evidence, Counter(tokens), len(tokens)))
    terms = sorted(set(analyze(request["query"])))
    df = Counter(term for _, counts, _ in indexed for term in counts)
    total = len(indexed)
    average = sum(length for _, _, length in indexed) / total if total else 0
    k1, b = config["scoring"]["k1"], config["scoring"]["b"]
    hits = []
    for evidence, counts, length in indexed:
        checkpoint()
        matched = [term for term in terms if term in counts]
        if matched:
            score = sum(math.log1p((total - df[t] + .5) / (df[t] + .5)) *
                        counts[t] * (k1 + 1) /
                        (counts[t] + k1 * (1 - b + b * length / average)) for t in matched)
            hits.append(dict(evidence=evidence, score=score, matched_terms=matched))
    hits.sort(key=lambda h: (-h["score"], h["evidence"]["doc_id"], h["evidence"]["revision"],
                             h["evidence"]["start"], h["evidence"]["end"]))
    top = [dict(rank=i + 1, **hit) for i, hit in enumerate(hits[:int(request["top_k"])])]
    # These public identities contain only the allowed view; a separate trusted
    # corpus-import CAS uses the full current index.
    index_sha = index_digest(selected, config)
    result = obj("retrieval", attempt_id=attempt_id, request_id=request["request_id"],
                 index_sha256=index_sha, policy_sha256=digest(policy),
                 retrieval_config_sha256=digest(config), allowed_view_sha256=index_sha,
                 status=("no_searchable_documents" if not indexed else
                         "empty_query_terms" if not terms else "matched" if hits else "no_match"),
                 allowed_chunk_count=len(pieces), statistical_chunk_count=total,
                 query_terms=terms, unknown_terms=[t for t in terms if not df[t]], top_hits=top)
    return validate(seal(result, "record_sha256"), "Retrieval", "record_schema")


def messages(query, evidence, template):
    user = dict(question=query, evidence=[dict(evidence_id=e["evidence_id"], text=e["text"])
                                          for e in evidence])
    return [dict(role="system", content=template["system"]),
            dict(role="user", content=canonical(user).decode("utf-8"))]


def pack(request, retrieval, actor_id, template):
    verify_seal(retrieval, "record_sha256")
    evidence = [h["evidence"] for h in retrieval["top_hits"]]
    dropped = []
    while True:
        material_bytes = sum(len(e["text"].encode("utf-8")) for e in evidence)
        chat = messages(request["query"], evidence, template)
        byte_count = len(canonical(chat))
        reason = ("material_bytes" if material_bytes > 12000 else
                  "message_bytes" if byte_count > 24576 else None)
        if reason is None:
            break
        require(bool(evidence), "input_budget")
        dropped.append(dict(evidence_id=evidence.pop()["evidence_id"], reason=reason))
    value = obj("packet", packet_id=new_id("packet"), attempt_id=retrieval["attempt_id"],
                owner_id=actor_id, task_id=request["task_id"], index_sha256=retrieval["index_sha256"],
                policy_sha256=retrieval["policy_sha256"],
                retrieval_config_sha256=retrieval["retrieval_config_sha256"], evidence=evidence,
                dropped=dropped, messages=chat, messages_sha256=digest(chat),
                message_bytes=byte_count, material_bytes=material_bytes, token_prechecks=[])
    return validate(seal(value, "packet_sha256"), "Packet", "record_schema")


def extract(packet):
    evidence = packet["evidence"]
    return dict(answer_type="answer" if evidence else "insufficient",
                claims=[dict(text=e["text"], citations=[dict(evidence_id=e["evidence_id"],
                                                            quote=e["text"])]) for e in evidence],
                follow_up="" if evidence else "当前允许的资料没有匹配片段，请补充资料或换一种具体问法。")
