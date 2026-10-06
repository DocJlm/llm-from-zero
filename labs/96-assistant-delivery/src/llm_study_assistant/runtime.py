"""Shared local application service. CLI and HTTP must call these operations."""

import base64
import copy
import threading
import time
from contextlib import contextmanager

from . import __version__
from .checking import check_candidate, source_visibility, verify_packet
from .jsonio import AppError, canonical, digest, new_id, obj, require, seal, sha, utc_us, verify_seal
from .resources import data, runtime_extensions, source_manifest, validate
from .network import NetworkClient
from .retrieval import allowed_documents, extract, index_digest, make_document, messages, pack, retrieve, verify_document
from .store import Store


class Runtime:
    def __init__(self, workspace, *, writable=False, initialize=False, corpus=None, policy=None, config=None,
                 run_timeout_ms=None):
        self.manifest, self.code_sha = source_manifest()
        self.retrieval_config = data("retrieval-config", "RetrievalConfig")
        self.template = data("prompt-template", "PromptTemplate")
        self.limits = data("limits", "Limits")["values"]
        self.extensions = runtime_extensions()
        self.process_instance = new_id("process")
        self.network = NetworkClient()
        self.cancelled = set()
        self.cancel_mutex = threading.Lock()
        self.run_timeout_ms = self.limits["run_timeout_ms"] if run_timeout_ms is None else run_timeout_ms
        require(type(self.run_timeout_ms) is int and 0 < self.run_timeout_ms <= self.limits["run_timeout_ms"], "run_limit")
        self.store = Store(workspace, writable=writable or initialize, initialize=initialize)
        try:
            if initialize:
                self._initialize(corpus, policy, config)
            with self.store.snapshot() as con:
                self._context(con)
            if self.store.writable:
                with self.store.transaction() as con:
                    self.store.put(con, "metadata", "code-" + self.code_sha, self.manifest)
                self._recover()
        except BaseException:
            self.close()
            raise

    def close(self):
        self.store.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _initialize(self, corpus, policy, config):
        corpus = data("course-pack", "CorpusPack") if corpus is None else validate(corpus, "CorpusPack")
        policy = data("default-policy", "Policy") if policy is None else validate(policy, "Policy")
        config = data("default-config", "RuntimeConfig") if config is None else validate(config, "RuntimeConfig")
        require(policy["actor_id"] == config["actor_id"], "owner_binding")
        require(set(policy["allowed_collections"]) <= set(policy["registered_collections"]), "collection_scope")
        documents = [make_document(d, 1, "bundled_original") for d in corpus["documents"]]
        self._corpus_limits(documents, policy)
        with self.store.transaction() as con:
            self.store.put(con, "configurations", digest(config), config)
            self.store.point(con, "current_configuration", "current", digest(config))
            self.store.put(con, "policy", "current", policy)
            for document in documents:
                self._put_document(con, document)

    def _context(self, con):
        config = validate(self.store.pointed(con, "current_configuration", "current"),
                          "RuntimeConfig", "record_schema")
        policy = validate(self.store.get(con, "policy", "current"), "Policy", "record_schema")
        require(config["actor_id"] == policy["actor_id"], "owner_binding")
        require(set(policy["allowed_collections"]) <= set(policy["registered_collections"]), "collection_scope")
        documents = self.store.current_documents(con)
        for document in documents:
            verify_document(document)
        return config, policy, documents

    def _corpus_limits(self, documents, policy):
        require(len({d["doc_id"] for d in documents}) == len(documents), "duplicate_document")
        require(len(documents) <= 64 and sum(d["text_bytes"] for d in documents) <= 1048576, "corpus_limit")
        require(all(d["collection_id"] in policy["registered_collections"] for d in documents), "collection_scope")

    def _put_document(self, con, document):
        key = document["doc_id"] + ":r" + str(document["revision"])
        self.store.put(con, "document_revisions", key, document)
        self.store.point(con, "current_documents", document["doc_id"], key)

    def _task(self, con, task_id, owner):
        value = validate(self.store.get(con, "tasks", task_id), "Task", "record_schema")
        require(value["task_id"] == task_id and value["owner_id"] == owner, "task_scope")
        return value

    def _put_attempt(self, con, attempt):
        validate(attempt, "Attempt", "record_schema")
        self.store.put(con, "attempts", attempt["attempt_id"], attempt,
                       task_id=attempt["task_id"], config_id=attempt["config_sha256"])

    def _event(self, con, attempt_id, stage, phase, status, code=None, artifact_id=None):
        seq = con.execute("SELECT coalesce(max(seq),0)+1 FROM events WHERE attempt_id=?", (attempt_id,)).fetchone()[0]
        event = validate(obj("event", attempt_id=attempt_id, seq=seq, process_instance=self.process_instance,
                             stage=stage, phase=phase, utc_us=utc_us(), monotonic_ns=time.monotonic_ns(),
                             status=status, code=code, artifact_id=artifact_id), "Event", "record_schema")
        self.store.event(con, event)

    @contextmanager
    def _stage(self, attempt_id, name, checkpoint):
        checkpoint()
        with self.store.transaction() as con:
            self._event(con, attempt_id, name, "start", "running")
        try:
            yield
            checkpoint()
        except BaseException as exc:
            with self.store.transaction() as con:
                self._event(con, attempt_id, name, "end", "cancelled" if isinstance(exc, AppError) and exc.code == "cancelled" else "failed",
                            exc.code if isinstance(exc, AppError) else "internal_error")
            raise
        else:
            with self.store.transaction() as con:
                self._event(con, attempt_id, name, "end", "passed")

    def _recover(self):
        # We own a newly acquired writer lock, not any historical process handle.
        # Do not kill old PIDs or replay network requests.
        with self.store.transaction() as con:
            for attempt in self.store.all(con, "attempts"):
                validate(attempt, "Attempt", "record_schema")
                if attempt["status"] not in ("queued", "running"):
                    continue
                events = self.store.events(con, attempt["attempt_id"])
                original = [e for e in events if e["stage"] != "recovery"]
                # Only the observed same-process interval can be recovered. The
                # lost wall interval is unknown; never subtract different clocks.
                elapsed = 0.0
                if original and original[0]["process_instance"] == original[-1]["process_instance"]:
                    elapsed = max(0, original[-1]["monotonic_ns"] - original[0]["monotonic_ns"]) / 1e6
                attempt.update(status="interrupted", stop_reason="parent_interrupted", ended_at_us=utc_us(),
                               elapsed_ms=elapsed)
                if attempt["transport_state"] in ("submission_possible", "submitted_unknown"):
                    attempt.update(transport_state="submitted_unknown", server_cleanup="unknown")
                self._put_attempt(con, attempt)
                self._event(con, attempt["attempt_id"], "recovery", "observation", "interrupted",
                            "elapsed_observed_lower_bound")

    def status(self):
        with self.store.snapshot() as con:
            config, policy, documents = self._context(con)
            attempts = self.store.all(con, "attempts")
            active = next((a["attempt_id"] for a in attempts if a["status"] == "running"), None)
            return validate(obj("runtime_status", app_version=__version__, actor_id=config["actor_id"],
                                code_manifest_sha256=self.code_sha, config_sha256=digest(config),
                                frontend_binding=None, index_sha256=index_digest(documents, self.retrieval_config),
                                policy_revision=policy["revision"], active_attempt_id=active,
                                queued_count=sum(a["status"] == "queued" for a in attempts),
                                capabilities=dict(extract=True, generate_configured=config["generation_profile"] is not None,
                                                  replay_cli=True, read_only=not self.store.writable)),
                            "RuntimeStatus", "record_schema")

    def _receipt(self, con, request, owner, target, result, revision=None, response=None):
        receipt = validate(obj("receipt", operation_id=request["operation_id"], owner_id=owner,
                               operation_kind=request["kind"], request_sha256=digest(request),
                               outcome="committed", target_id=target, result_revision=revision,
                               result_sha256=digest(result), committed_at_us=utc_us(), reason=None),
                           "Receipt", "record_schema")
        self.store.put(con, "operations", request["operation_id"],
                       dict(request=request, receipt=receipt, response=response))
        return receipt

    def _existing(self, con, request, owner):
        value = self.store.get(con, "operations", request["operation_id"], required=False)
        if value is None:
            return None
        receipt = validate(value["receipt"], "Receipt", "record_schema")
        require(receipt["request_sha256"] == digest(value["request"]), "record_digest")
        require(receipt["owner_id"] == owner, "operation_scope")
        require(receipt["request_sha256"] == digest(request), "operation_conflict")
        self._operation_scope(con, value, owner)
        return value

    def _operation_scope(self, con, operation, owner):
        request = operation["request"]
        receipt = operation["receipt"]
        require(receipt["owner_id"] == owner, "operation_scope")
        if request["kind"] == "task_create":
            self._task(con, receipt["target_id"], owner)
        elif request["kind"] in ("save_note", "review"):
            draft, packet, visibility = self._draft(con, request["draft_id"], owner)
            require(draft["task_id"] == request["task_id"], "draft_scope")
            require(visibility != "redacted", "source_forbidden")
        elif request["kind"] == "cancel":
            attempt = self.store.get(con, "attempts", request["attempt_id"])
            require(attempt["owner_id"] == owner, "attempt_scope")
            self._task(con, attempt["task_id"], owner)

    def operation(self, operation_id):
        validate(operation_id, "Id")
        with self.store.snapshot() as con:
            config, _, _ = self._context(con)
            value = self.store.get(con, "operations", operation_id)
            validate(value["receipt"], "Receipt", "record_schema")
            require(digest(value["request"]) == value["receipt"]["request_sha256"], "record_digest")
            self._operation_scope(con, value, config["actor_id"])
            return value["receipt"]

    def create_task(self, request):
        validate(request, "TaskCreate")
        with self.store.transaction() as con:
            config, _, _ = self._context(con)
            old = self._existing(con, request, config["actor_id"])
            if old:
                return old["response"]
            require(self.store.get(con, "tasks", request["task_id"], required=False) is None, "task_conflict")
            task = validate(obj("task", task_id=request["task_id"], owner_id=config["actor_id"],
                                title=request["title"], created_at_us=utc_us()), "Task", "record_schema")
            self.store.put(con, "tasks", task["task_id"], task)
            self._receipt(con, request, config["actor_id"], task["task_id"], task, response=task)
            return task

    def import_documents(self, request):
        validate(request, "CorpusImport")
        require(len(canonical(request)) <= 2097152, "body_too_large")
        with self.store.transaction() as con:
            config, policy, documents = self._context(con)
            old = self._existing(con, request, config["actor_id"])
            if old:
                return old["receipt"]
            require(request["expected_index_sha256"] == index_digest(documents, self.retrieval_config), "index_conflict")
            current = {d["doc_id"]: d for d in documents}
            require(len({d["doc_id"] for d in request["documents"]}) == len(request["documents"]), "duplicate_document")
            changes = []
            for source in request["documents"]:
                previous = current.get(source["doc_id"])
                if previous:
                    require(previous["collection_id"] == source["collection_id"], "collection_migration")
                    if all(previous[key] == source[key] for key in source):
                        continue
                value = make_document(source, previous["revision"] + 1 if previous else 1, "operator_import")
                changes.append(value)
                current[value["doc_id"]] = value
            self._corpus_limits(list(current.values()), policy)
            for document in changes:
                self._put_document(con, document)
            result = dict(index_sha256=index_digest(list(current.values()), self.retrieval_config),
                          changed_documents=[d["doc_id"] for d in changes])
            return self._receipt(con, request, config["actor_id"], "corpus", result)

    def update_policy(self, request):
        validate(request, "PolicyUpdate")
        with self.store.transaction() as con:
            config, policy, _ = self._context(con)
            old = self._existing(con, request, config["actor_id"])
            if old:
                return old["receipt"]
            require(policy["revision"] == request["expected_revision"], "revision_conflict")
            require(set(request["allowed_collections"]) <= set(policy["registered_collections"]), "collection_scope")
            for key in ("allowed_collections", "denied_documents", "allow_note_write", "allow_review"):
                policy[key] = request[key]
            policy["revision"] += 1
            validate(policy, "Policy")
            self.store.put(con, "policy", "current", policy)
            return self._receipt(con, request, config["actor_id"], "policy", policy, policy["revision"])

    def configure_model(self, request):
        validate(request, "ModelConfigure")
        with self.store.transaction() as con:
            config, _, _ = self._context(con)
            old = self._existing(con, request, config["actor_id"])
            if old:
                return old["receipt"]
            require(digest(config) == request["expected_config_sha256"], "config_conflict")
            config["generation_profile"] = request["generation_profile"]
            validate(config, "RuntimeConfig")
            self.store.put(con, "configurations", digest(config), config)
            self.store.point(con, "current_configuration", "current", digest(config))
            return self._receipt(con, request, config["actor_id"], "configuration", config)

    def ask_wait(self, request, *, parent_attempt_id=None, identity_request=None):
        aid, created = self.accept_request(request, parent_attempt_id=parent_attempt_id,
                                          identity_request=identity_request)
        return self.run_accepted(aid) if created else self.read_attempt(aid)

    def accept_request(self, request, *, parent_attempt_id=None, identity_request=None, queued=False):
        validate(request, "AskRequest")
        require(len(canonical(request)) <= 262144, "body_too_large")
        require(len(request["query"].encode("utf-8")) <= 4096, "query_bytes")
        identity = request if identity_request is None else identity_request
        started = time.monotonic_ns()
        with self.store.transaction() as con:
            config, policy, documents = self._context(con)
            self._task(con, request["task_id"], config["actor_id"])
            prior = self.store.get(con, "requests", request["request_id"], required=False)
            if prior:
                require(prior["identity_sha256"] == digest(identity), "request_conflict")
                prior_id = prior["attempt_id"]
            else:
                prior_id = None
                allowed_documents(documents, policy, request["collections"])
                active = [a for a in self.store.all(con, "attempts") if a["status"] in ("queued", "running")]
                if queued:
                    require(sum(a["status"] == "queued" for a in active) < 4, "queue_full")
                else:
                    require(not active, "runtime_busy")
                attempt = obj("attempt", attempt_id=new_id("attempt"), request_id=request["request_id"],
                              task_id=request["task_id"], owner_id=config["actor_id"], parent_attempt_id=parent_attempt_id,
                              request=copy.deepcopy(request), request_sha256=digest(request), config_sha256=digest(config),
                              code_manifest_sha256=self.code_sha, status="queued", stop_reason=None,
                              transport_state="not_sent" if request["mode"] == "generate" else "not_requested",
                              server_cleanup="not_requested", packet_id=None, check_id=None, draft_id=None,
                              accepted_at_us=utc_us(), started_at_us=None, ended_at_us=None, elapsed_ms=None)
                self._put_attempt(con, attempt)
                self.store.put(con, "requests", request["request_id"],
                               dict(attempt_id=attempt["attempt_id"], identity=identity, identity_sha256=digest(identity)),
                               attempt_id=attempt["attempt_id"])
                self.store.put(con, "metadata", "run-control-" + attempt["attempt_id"],
                               dict(run_timeout_ms=self.run_timeout_ms,
                                     trusted_override=self.run_timeout_ms != self.limits["run_timeout_ms"],
                                     accepted_monotonic_ns=started, process_instance=self.process_instance))
                self._event(con, attempt["attempt_id"], "request", "start", "running")
                self._event(con, attempt["attempt_id"], "request", "end", "passed")
        return (prior_id, False) if prior_id is not None else (attempt["attempt_id"], True)

    def run_accepted(self, aid):
        validate(aid, "Id")
        with self.store.transaction() as con:
            attempt = validate(self.store.get(con, "attempts", aid), "Attempt", "record_schema")
            require(attempt["status"] == "queued", "attempt_not_queued")
            require(not any(a["status"] == "running" for a in self.store.all(con, "attempts")), "runtime_busy")
            control = self.store.get(con, "metadata", "run-control-" + aid)
            require(control.get("process_instance") == self.process_instance, "attempt_process_scope")
            started = control["accepted_monotonic_ns"]
            deadline = started + control["run_timeout_ms"] * 1000000
            current_config, policy, documents = self._context(con)
            config = validate(self.store.get(con, "configurations", attempt["config_sha256"]), "RuntimeConfig", "record_schema")
            require(config["actor_id"] == current_config["actor_id"] == attempt["owner_id"], "owner_binding")
            request = attempt["request"]
            attempt.update(status="running", started_at_us=utc_us())
            self._put_attempt(con, attempt)

        def checkpoint():
            with self.cancel_mutex:
                require(aid not in self.cancelled, "cancelled")
            require(time.monotonic_ns() < deadline, "deadline")

        try:
            with self._stage(aid, "allowed_view", checkpoint):
                visible = allowed_documents(documents, policy, request["collections"])
            with self._stage(aid, "retrieve", checkpoint):
                retrieval = retrieve(request, visible, policy, self.retrieval_config, aid, checkpoint)
                with self.store.transaction() as con:
                    self.store.put(con, "retrievals", aid, retrieval, attempt_id=aid)
            with self._stage(aid, "pack", checkpoint):
                packet = pack(request, retrieval, config["actor_id"], self.template)
                attempt["packet_id"] = packet["packet_id"]
                with self.store.transaction() as con:
                    self.store.put(con, "packets", packet["packet_id"], packet, attempt_id=aid)
                    self._put_attempt(con, attempt)
            if request["mode"] == "generate":
                raw, artifact, source_raw = self._generate(attempt, packet, config, deadline, checkpoint)
            else:
                mode_stage = "extract" if request["mode"] == "extract" else "replay"
                with self._stage(aid, mode_stage, checkpoint):
                    if request["mode"] == "extract":
                        raw = canonical(extract(packet))
                    else:
                        library = data("replay-fixtures", "ReplayLibrary")
                        fixture = next((f for f in library["fixtures"] if f["fixture_id"] == request["fixture_id"]), None)
                        require(fixture is not None, "fixture_missing")
                        require(all(request[key] == fixture[key] for key in ("query", "collections", "top_k")), "fixture_binding")
                        require(set(fixture["required_evidence_ids"]) <= {e["evidence_id"] for e in packet["evidence"]}, "fixture_binding")
                        raw = base64.b64decode(fixture["raw_base64"], validate=True)
                        require(len(raw) == fixture["raw_bytes"] and sha(raw) == fixture["raw_sha256"], "fixture_digest")
                    artifact = validate(obj("raw_artifact", artifact_id=new_id("artifact"), attempt_id=aid,
                                            role="extracted_candidate" if request["mode"] == "extract" else "fixture_candidate",
                                            sha256=sha(raw), byte_count=len(raw), complete=True, media_type="application/json",
                                            http_status=None, headers=None, headers_complete=False), "RawArtifact", "record_schema")
                    with self.store.transaction() as con:
                        self.store.put(con, "raw_artifacts", artifact["artifact_id"], artifact, attempt_id=aid, body=raw)
                source_raw = raw
            with self._stage(aid, "check", checkpoint):
                with self.store.snapshot() as con:
                    _, current_policy, current_documents = self._context(con)
                    originals = self.store.all(con, "document_revisions")
                check, answer = check_candidate(raw, artifact, packet, attempt, originals, current_documents,
                                                current_policy, self.retrieval_config, source_raw=source_raw)
                attempt["check_id"] = check["check_id"]
                with self.store.transaction() as con:
                    self.store.put(con, "checks", check["check_id"], check, attempt_id=aid)
                    self._put_attempt(con, attempt)
                require(check["mechanical_pass"], next((v["code"] for v in check["layers"] if v["status"] == "rejected"), "check_failed"))
            with self._stage(aid, "persist", checkpoint):
                draft = seal(obj("draft", draft_id=new_id("draft"), attempt_id=aid, task_id=attempt["task_id"],
                                 owner_id=attempt["owner_id"], packet_id=packet["packet_id"], check_id=check["check_id"],
                                 origin=request["mode"], answer=answer, candidate_sha256=sha(raw),
                                 initial_review_state="not_applicable" if request["mode"] == "extract" else "unreviewed",
                                 created_at_us=utc_us()), "draft_sha256")
                validate(draft, "Draft", "record_schema")
                with self.store.transaction() as con:
                    self.store.put(con, "drafts", draft["draft_id"], draft, attempt_id=aid,
                                   packet_id=packet["packet_id"], check_id=check["check_id"])
                    attempt["draft_id"] = draft["draft_id"]
                    self._put_attempt(con, attempt)
            checkpoint()
            attempt.update(status="completed", stop_reason="completed")
        except AppError as exc:
            attempt.update(status="cancelled" if exc.code == "cancelled" else "failed", stop_reason=exc.code)
        except Exception:
            attempt.update(status="failed", stop_reason="internal_error", ended_at_us=utc_us(),
                           elapsed_ms=(time.monotonic_ns() - started) / 1e6)
            with self.store.transaction() as con:
                self._put_attempt(con, attempt)
            raise
        attempt.update(ended_at_us=utc_us(), elapsed_ms=(time.monotonic_ns() - started) / 1e6)
        with self.store.transaction() as con:
            self._put_attempt(con, attempt)
        return self.read_attempt(aid)

    def cancel(self, request):
        validate(request, "CancelRequest")
        with self.store.transaction() as con:
            config, _, _ = self._context(con)
            old = self._existing(con, request, config["actor_id"])
            if old:
                return old["receipt"]
            attempt = validate(self.store.get(con, "attempts", request["attempt_id"]), "Attempt", "record_schema")
            require(attempt["owner_id"] == config["actor_id"], "attempt_scope")
            self._task(con, attempt["task_id"], config["actor_id"])
            require(attempt["status"] in ("queued", "running"), "already_terminal")
            receipt = self._receipt(con, request, config["actor_id"], request["attempt_id"],
                                    dict(attempt_id=request["attempt_id"], cancellation_intent_accepted=True))
        with self.cancel_mutex:
            self.cancelled.add(request["attempt_id"])
        return receipt

    def _exchange(self, attempt, role, profile, request, deadline, checkpoint):
        aid = attempt["attempt_id"]
        prefix = "tokenize" if role == "tokenize" else "generation"
        raw_request = canonical(request)
        def metadata(which, raw, complete):
            return obj("raw_artifact", artifact_id=new_id("artifact"), attempt_id=aid, role=prefix + "_" + which,
                       sha256=sha(raw), byte_count=len(raw), complete=complete, media_type="application/json" if which == "request" else None,
                       http_status=None, headers=None, headers_complete=False)
        sent = metadata("request", raw_request, True)
        received = metadata("response", b"", False)
        with self.store.transaction() as con:
            self.store.put(con, "raw_artifacts", sent["artifact_id"], sent, attempt_id=aid, body=raw_request)
            self.store.put(con, "raw_artifacts", received["artifact_id"], received, attempt_id=aid, body=b"")

        def grant(_result):
            with self.store.transaction() as con:
                if role == "generate":
                    attempt.update(transport_state="submission_possible", server_cleanup="unknown")
                    self._put_attempt(con, attempt)
                self._event(con, aid, role, "observation", "running", "send_intent_saved", sent["artifact_id"])

        def update(result, phase):
            headers = result["headers"]
            media_types = [v for k, v in headers or [] if k.lower() == "content-type"]
            media_type = media_types[0] if len(media_types) == 1 and len(media_types[0]) <= 80 else None
            received.update(sha256=sha(result["body"]), byte_count=len(result["body"]), complete=result["complete"],
                            media_type=media_type, http_status=result["status"], headers=headers,
                            headers_complete=result["headers_complete"])
            validate(received, "RawArtifact", "record_schema")
            with self.store.transaction() as con:
                self.store.put(con, "raw_artifacts", received["artifact_id"], received, attempt_id=aid, body=result["body"])
                if phase == "finished":
                    self.store.put(con, "metadata", "network-" + received["artifact_id"],
                                   dict(request_artifact_id=sent["artifact_id"], response_artifact_id=received["artifact_id"],
                                        role=role, error=result["error"], granted=result["granted"], worker=result["worker"]))
                    if role == "generate" and result["granted"]:
                        attempt["transport_state"] = ("complete_response" if result["status"] == 200 else "http_error") if result["complete"] else "submitted_unknown"
                        self._put_attempt(con, attempt)
                self._event(con, aid, role, "observation", "failed" if result["error"] else
                            "passed" if result["complete"] else "running",
                            result["error"] or ("response_complete" if result["complete"] else "body_prefix" if phase == "body" else "response_headers"),
                            received["artifact_id"])
        result = self.network.exchange(role, profile, raw_request, deadline, checkpoint=checkpoint,
                                       before_grant=grant, on_update=update)
        return received, result

    @staticmethod
    def _exchange_ok(result, role):
        code = result["error"]
        if code == "connect_failed":
            code = "tokenize_not_sent" if role == "tokenize" else "backend_not_sent"
        require(code is None, code or "backend_outcome_unknown")
        require(result["complete"], "backend_incomplete")
        require(result["status"] == 200, "tokenize_http_error" if role == "tokenize" else "backend_http_error")

    def _generate(self, attempt, packet, config, deadline, checkpoint):
        from . import vllm
        response_artifact = None
        try:
            require(bool(packet["evidence"]), "no_evidence")
            profile = config["generation_profile"]
            require(profile is not None, "backend_not_configured")
            with self._stage(attempt["attempt_id"], "tokenize", checkpoint):
                for _ in range(6):
                    artifact, result = self._exchange(attempt, "tokenize", profile, vllm.request("tokenize", profile, packet), deadline, checkpoint)
                    self._exchange_ok(result, "tokenize")
                    precheck = vllm.token_precheck(result["body"], artifact["artifact_id"])
                    packet["token_prechecks"].append(precheck)
                    seal(packet, "packet_sha256")
                    with self.store.transaction() as con:
                        self.store.put(con, "packets", packet["packet_id"], packet, attempt_id=attempt["attempt_id"])
                    if precheck["passed"]:
                        break
                    require(len(packet["evidence"]) > 1 and len(packet["token_prechecks"]) < 6, "input_budget")
                    packet["dropped"].append(dict(evidence_id=packet["evidence"].pop()["evidence_id"], reason="token_budget"))
                    packet["messages"] = messages(attempt["request"]["query"], packet["evidence"], self.template)
                    packet["messages_sha256"] = digest(packet["messages"])
                    packet["message_bytes"] = len(canonical(packet["messages"]))
                    packet["material_bytes"] = sum(len(e["text"].encode("utf-8")) for e in packet["evidence"])
                    seal(packet, "packet_sha256")
                    with self.store.transaction() as con:
                        self.store.put(con, "packets", packet["packet_id"], packet, attempt_id=attempt["attempt_id"])
            with self._stage(attempt["attempt_id"], "generate", checkpoint):
                response_artifact, result = self._exchange(attempt, "generate", profile, vllm.request("generate", profile, packet), deadline, checkpoint)
                self._exchange_ok(result, "generate")
                raw = vllm.candidate(result["body"], profile, packet["token_prechecks"][-1])
            return raw, response_artifact, result["body"]
        except AppError as exc:
            with self.store.transaction() as con:
                _, policy, documents = self._context(con)
                visible = [d for d in documents if d["collection_id"] in attempt["request"]["collections"]
                           and d["collection_id"] in policy["allowed_collections"] and d["doc_id"] not in policy["denied_documents"]]
                check = obj("check", check_id=new_id("check"), attempt_id=attempt["attempt_id"], packet_id=packet["packet_id"],
                            candidate_artifact_id=response_artifact["artifact_id"] if response_artifact else None,
                            candidate_sha256=None, mechanical_pass=False,
                            layers=[dict(layer=layer, status="rejected" if layer == "backend" else "not_run",
                                         code=exc.code if layer == "backend" else "previous_layer_failed", detail="")
                                    for layer in ("backend", "parse", "schema", "binding", "citations", "current_sources")],
                            quote_locations=[], checked_policy_sha256=digest(policy),
                            checked_index_sha256=index_digest(visible, self.retrieval_config), created_at_us=utc_us())
                validate(check, "Check", "record_schema")
                self.store.put(con, "checks", check["check_id"], check, attempt_id=attempt["attempt_id"])
                attempt["check_id"] = check["check_id"]
                self._put_attempt(con, attempt)
            raise

    def _packet(self, con, packet_id, attempt):
        try:
            packet = self.store.get(con, "packets", packet_id)
        except AppError as exc:
            raise AppError("record_integrity", "尝试所引用的材料包缺失或摘要损坏。") from exc
        require(packet["packet_id"] == packet_id and packet["attempt_id"] == attempt["attempt_id"] and
                packet["task_id"] == attempt["task_id"] and packet["owner_id"] == attempt["owner_id"], "packet_binding")
        verify_packet(packet, self.store.all(con, "document_revisions"))
        return packet

    def _latest_review(self, con, draft, packet):
        values = [self.store.get(con, "reviews", row[0]) for row in con.execute(
            "SELECT id FROM reviews WHERE draft_id=?", (draft["draft_id"],))]
        for value in values:
            validate(value, "Review", "record_schema")
            require(value["draft_id"] == draft["draft_id"] and
                    value["candidate_sha256"] == draft["candidate_sha256"] and
                    value["packet_sha256"] == packet["packet_sha256"] and
                    value["task_id"] == draft["task_id"] and value["owner_id"] == draft["owner_id"], "review_binding")
        return max(values, key=lambda v: (v["created_at_us"], v["review_id"])) if values else None

    def _view(self, con, attempt_id, artifact_id=None, after_seq=0):
        config, policy, documents = self._context(con)
        attempt = validate(self.store.get(con, "attempts", attempt_id), "Attempt", "record_schema")
        require(attempt["attempt_id"] == attempt_id and attempt["owner_id"] == config["actor_id"], "attempt_scope")
        self._task(con, attempt["task_id"], config["actor_id"])
        require(attempt["request_sha256"] == digest(attempt["request"]), "record_digest")
        require(digest(self.store.get(con, "configurations", attempt["config_sha256"])) == attempt["config_sha256"], "record_digest")
        require(digest(self.store.get(con, "metadata", "code-" + attempt["code_manifest_sha256"])) ==
                attempt["code_manifest_sha256"], "record_digest")
        packet = self._packet(con, attempt["packet_id"], attempt) if attempt["packet_id"] else None
        visibility = source_visibility(packet, documents, policy) if packet else "current"
        if not set(attempt["request"]["collections"]) <= set(policy["allowed_collections"]):
            visibility = "redacted"
        check = validate(self.store.get(con, "checks", attempt["check_id"]), "Check", "record_schema") if attempt["check_id"] else None
        artifacts = [validate(self.store.get(con, "raw_artifacts", row[0]), "RawArtifact", "record_schema")
                     for row in con.execute("SELECT id FROM raw_artifacts WHERE attempt_id=? ORDER BY id", (attempt_id,))]
        raw_by_id = {}
        for artifact in artifacts:
            raw = self.store.raw_body(con, artifact["artifact_id"])
            require(artifact["attempt_id"] == attempt_id and artifact["sha256"] == sha(raw) and
                    artifact["byte_count"] == len(raw), "artifact_integrity")
            raw_by_id[artifact["artifact_id"]] = raw
        require(artifact_id is None or artifact_id in raw_by_id, "artifact_scope")
        candidate_raw = None
        if check:
            require(check["attempt_id"] == attempt_id and check["packet_id"] == attempt["packet_id"], "check_binding")
            if check["candidate_artifact_id"] is not None:
                require(check["candidate_artifact_id"] in raw_by_id, "artifact_missing")
                if check["candidate_sha256"] is not None:
                    candidate_raw = raw_by_id[check["candidate_artifact_id"]]
                    if attempt["request"]["mode"] == "generate":
                        from . import vllm
                        original_config = self.store.get(con, "configurations", attempt["config_sha256"])
                        require(packet is not None and bool(packet["token_prechecks"]), "packet_binding")
                        candidate_raw = vllm.candidate(candidate_raw, original_config["generation_profile"], packet["token_prechecks"][-1])
                    require(sha(candidate_raw) == check["candidate_sha256"], "raw_digest")
        draft = review = None
        if attempt["draft_id"]:
            draft = validate(self.store.get(con, "drafts", attempt["draft_id"]), "Draft", "record_schema")
            verify_seal(draft, "draft_sha256")
            require(check is not None and packet is not None and check["mechanical_pass"] and
                    draft["attempt_id"] == attempt_id and draft["packet_id"] == packet["packet_id"] and
                    draft["check_id"] == check["check_id"] and draft["candidate_sha256"] == check["candidate_sha256"] and
                    draft["origin"] == attempt["request"]["mode"] and
                    draft["task_id"] == attempt["task_id"] and draft["owner_id"] == config["actor_id"], "draft_binding")
            from .jsonio import loads
            candidate_cap = self.extensions["extract_candidate_bytes"] if draft["origin"] == "extract" else 16384
            require(candidate_raw is not None and draft["answer"] == loads(candidate_raw, cap=candidate_cap), "draft_binding")
            review = self._latest_review(con, draft, packet)
        events = self.store.events(con, attempt_id)
        for seq, event in enumerate(events, 1):
            validate(event, "Event", "record_schema")
            require(event["attempt_id"] == attempt_id and event["seq"] == seq, "event_binding")
        pending = [event for event in events if event["seq"] > after_seq]
        page = pending[:128]
        requested = None if artifact_id is None else dict(
            metadata=next(a for a in artifacts if a["artifact_id"] == artifact_id),
            body_base64=base64.b64encode(raw_by_id[artifact_id]).decode("ascii"))
        if visibility == "redacted":
            packet = check = draft = review = requested = None
            artifacts = []
            attempt = copy.deepcopy(attempt)
            attempt["request"]["query"] = "内容已按当前资料范围隐藏。"
            if "fixture_id" in attempt["request"]:
                attempt["request"]["fixture_id"] = "redacted"
        return validate(obj("attempt_view", attempt=attempt, visibility=visibility,
                            redaction_reason="source_forbidden" if visibility == "redacted" else None,
                            packet=packet, check=check, draft=draft, review=review,
                            events=page, next_event_seq=page[-1]["seq"] if page else after_seq,
                            events_complete=len(pending) <= 128, artifacts=artifacts, requested_artifact=requested),
                        "AttemptView", "record_schema")

    def read_attempt(self, attempt_id, artifact_id=None, after_seq=0):
        validate(attempt_id, "Id")
        if artifact_id is not None:
            validate(artifact_id, "Id")
        require(type(after_seq) is int and 0 <= after_seq <= 10000, "event_cursor")
        with self.store.snapshot() as con:
            return self._view(con, attempt_id, artifact_id, after_seq)

    def _draft(self, con, draft_id, owner):
        draft = validate(self.store.get(con, "drafts", draft_id), "Draft", "record_schema")
        require(draft["draft_id"] == draft_id and draft["owner_id"] == owner, "draft_scope")
        view = self._view(con, draft["attempt_id"])
        require(view["attempt"]["status"] == "completed", "draft_unavailable")
        require(view["attempt"]["draft_id"] == draft_id, "draft_binding")
        if view["visibility"] == "redacted":
            return draft, None, "redacted"
        return view["draft"], view["packet"], view["visibility"]

    def save_note(self, request):
        validate(request, "SaveRequest")
        with self.store.transaction() as con:
            config, policy, _ = self._context(con)
            owner = config["actor_id"]
            old = self._existing(con, request, owner)
            if old:
                return old["receipt"]
            require(policy["allow_note_write"], "note_write_forbidden")
            self._task(con, request["task_id"], owner)
            draft, packet, visibility = self._draft(con, request["draft_id"], owner)
            require(draft["task_id"] == request["task_id"], "draft_scope")
            require(visibility != "redacted", "source_forbidden")
            require(visibility != "historical", "source_stale")
            current = self.store.pointed(con, "notes", request["note_id"], required=False)
            if current:
                validate(current, "Note", "record_schema")
                verify_seal(current, "note_sha256")
                require(current["owner_id"] == owner and current["task_id"] == request["task_id"], "note_scope")
            revision = current["revision"] if current else 0
            require(request["expected_revision"] == revision, "revision_conflict")
            review = self._latest_review(con, draft, packet)
            note = seal(obj("note", note_id=request["note_id"], owner_id=owner, task_id=request["task_id"],
                            revision=revision + 1, draft_id=draft["draft_id"], packet_id=packet["packet_id"],
                            candidate_sha256=draft["candidate_sha256"], origin=draft["origin"], title=request["title"],
                            annotation=request["annotation"], annotation_origin="reader", answer=draft["answer"],
                            saved_review_state=review["overall"] if review else draft["initial_review_state"],
                            operation_id=request["operation_id"], created_at_us=utc_us()), "note_sha256")
            validate(note, "Note", "record_schema")
            key = note["note_id"] + ":r" + str(note["revision"])
            self.store.put(con, "note_revisions", key, note, draft_id=draft["draft_id"])
            self.store.point(con, "notes", note["note_id"], key)
            return self._receipt(con, request, owner, note["note_id"], note, note["revision"])

    def review(self, request):
        validate(request, "ReviewRequest")
        with self.store.transaction() as con:
            config, policy, _ = self._context(con)
            owner = config["actor_id"]
            old = self._existing(con, request, owner)
            if old:
                return old["response"]
            require(policy["allow_review"], "review_forbidden")
            self._task(con, request["task_id"], owner)
            draft, packet, visibility = self._draft(con, request["draft_id"], owner)
            require(visibility != "redacted", "source_forbidden")
            require(draft["task_id"] == request["task_id"] and
                    draft["candidate_sha256"] == request["candidate_sha256"], "review_binding")
            require(draft["origin"] != "extract", "review_not_applicable")
            indices = [r["claim_index"] for r in request["claim_reviews"]]
            count = len(draft["answer"]["claims"])
            require(sorted(indices) == list(range(count)), "review_coverage")
            require((count == 0) == (request["no_claims_reason"] is not None), "review_coverage")
            verdicts = {r["verdict"] for r in request["claim_reviews"]}
            overall = ("not_applicable" if not count else "unsupported" if "unsupported" in verdicts else
                       "partial" if "partial" in verdicts else "unknown" if "unknown" in verdicts else "supported")
            value = validate(obj("review_record", review_id=new_id("review"), operation_id=request["operation_id"],
                                 owner_id=owner, task_id=request["task_id"], draft_id=draft["draft_id"],
                                 candidate_sha256=draft["candidate_sha256"], packet_sha256=packet["packet_sha256"],
                                 claim_reviews=request["claim_reviews"], no_claims_reason=request["no_claims_reason"],
                                 overall=overall, created_at_us=utc_us()), "Review", "record_schema")
            self.store.put(con, "reviews", value["review_id"], value, draft_id=draft["draft_id"])
            self._receipt(con, request, owner, value["review_id"], value, response=value)
            return value

    def _note_view(self, con, note_id):
        config, _, _ = self._context(con)
        note = validate(self.store.pointed(con, "notes", note_id), "Note", "record_schema")
        verify_seal(note, "note_sha256")
        require(note["note_id"] == note_id and note["owner_id"] == config["actor_id"], "note_scope")
        draft, packet, visibility = self._draft(con, note["draft_id"], config["actor_id"])
        require(note["task_id"] == draft["task_id"] and note["candidate_sha256"] == draft["candidate_sha256"] and
                note["packet_id"] == draft["packet_id"] and note["answer"] == draft["answer"] and
                note["origin"] == draft["origin"], "note_binding")
        review = self._latest_review(con, draft, packet) if packet else None
        return validate(obj("note_view", note_id=note_id, visibility=visibility,
                            redaction_reason="source_forbidden" if visibility == "redacted" else None,
                            note=None if visibility == "redacted" else note, latest_review=review), "NoteView", "record_schema")

    def read_note(self, note_id):
        validate(note_id, "Id")
        with self.store.snapshot() as con:
            return self._note_view(con, note_id)

    def note_source(self, note_id):
        validate(note_id, "Id")
        with self.store.snapshot() as con:
            note_view = self._note_view(con, note_id)
            require(note_view["visibility"] != "redacted", "source_forbidden")
            draft = self.store.get(con, "drafts", note_view["note"]["draft_id"])
            return self._view(con, draft["attempt_id"])

    def recompute_wait(self, request):
        new_request = self.recompute_request(request)
        return self.ask_wait(new_request, parent_attempt_id=request["source_attempt_id"], identity_request=request)

    def recompute_request(self, request):
        validate(request, "RecomputeRequest")
        original = self.read_attempt(request["source_attempt_id"])
        require(original["visibility"] != "redacted", "source_forbidden")
        new_request = copy.deepcopy(original["attempt"]["request"])
        new_request.pop("fixture_id", None)
        new_request.update(request_id=request["request_id"], mode="extract")
        return new_request

    def read_task(self, task_id):
        validate(task_id, "Id")
        with self.store.snapshot() as con:
            config, _, _ = self._context(con)
            return self._task(con, task_id, config["actor_id"])

    @staticmethod
    def _page(items, kind, id_field, limit, cursor, time_field="created_at_us"):
        from .jsonio import loads
        require(type(limit) is int and 1 <= limit <= 100, "page_limit")
        def key(item):
            return item[time_field], item[id_field]
        items.sort(key=key, reverse=True)
        if cursor is not None:
            validate(cursor, "Cursor")
            try:
                decoded = loads(base64.b64decode(cursor + "=" * (-len(cursor) % 4), altchars=b"-_", validate=True), cap=192)
            except (ValueError, AppError) as exc:
                raise AppError("page_cursor") from exc
            require(isinstance(decoded, dict) and set(decoded) == {"time", "id"}, "page_cursor")
            validate(decoded["time"], "Time", "page_cursor")
            validate(decoded["id"], "Id", "page_cursor")
            items = [item for item in items if key(item) < (decoded["time"], decoded["id"])]
        more = len(items) > limit
        result = items[:limit]
        next_cursor = None
        if more:
            last = result[-1]
            next_cursor = base64.urlsafe_b64encode(canonical(dict(time=last[time_field], id=last[id_field]))).decode().rstrip("=")
        return obj(kind, items=result, next_cursor=next_cursor)

    def tasks(self, limit=20, cursor=None):
        with self.store.snapshot() as con:
            config, _, _ = self._context(con)
            values = [validate(t, "Task", "record_schema") for t in self.store.all(con, "tasks")
                      if t["owner_id"] == config["actor_id"]]
        return validate(self._page(values, "task_page", "task_id", limit, cursor), "TaskPage", "record_schema")

    def history(self, task_id, limit=20, cursor=None):
        validate(task_id, "Id")
        with self.store.snapshot() as con:
            config, _, _ = self._context(con)
            self._task(con, task_id, config["actor_id"])
            values = []
            for row in con.execute("SELECT id FROM attempts WHERE task_id=?", (task_id,)):
                attempt = validate(self.store.get(con, "attempts", row[0]), "Attempt", "record_schema")
                require(attempt["owner_id"] == config["actor_id"] and attempt["task_id"] == task_id, "attempt_scope")
                values.append(dict(attempt_id=attempt["attempt_id"], task_id=task_id, mode=attempt["request"]["mode"],
                                   status=attempt["status"], accepted_at_us=attempt["accepted_at_us"], stop_reason=attempt["stop_reason"]))
        return validate(self._page(values, "attempt_page", "attempt_id", limit, cursor, "accepted_at_us"),
                        "AttemptPage", "record_schema")

    def notes(self, limit=20, cursor=None):
        with self.store.snapshot() as con:
            config, _, _ = self._context(con)
            values = []
            for row in con.execute("SELECT id FROM notes"):
                note = self.store.pointed(con, "notes", row[0])
                if note["owner_id"] != config["actor_id"]:
                    continue
                view = self._note_view(con, row[0])
                values.append(dict(note_id=note["note_id"], task_id=note["task_id"], revision=note["revision"],
                                   title=None if view["visibility"] == "redacted" else note["title"],
                                   origin=note["origin"], visibility=view["visibility"], created_at_us=note["created_at_us"]))
        return validate(self._page(values, "note_page", "note_id", limit, cursor), "NotePage", "record_schema")
