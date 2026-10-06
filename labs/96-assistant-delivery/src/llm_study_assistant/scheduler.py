"""One active attempt, bounded pending work, deadlines starting at acceptance."""

import threading
from collections import deque

from .jsonio import AppError, new_id, obj, require
from .resources import validate


class Scheduler:
    def __init__(self, runtime):
        self.runtime = runtime
        self.condition = threading.Condition()
        self.pending = deque()
        self.active = None
        self.stopping = False
        self.failed = None
        self.thread = threading.Thread(target=self._work, name="llm-study-attempts", daemon=False)
        self.thread.start()

    def submit(self, request, *, parent_attempt_id=None, identity_request=None):
        with self.condition:
            require(not self.stopping and self.failed is None, "service_unavailable")
            aid, created = self.runtime.accept_request(request, queued=True, parent_attempt_id=parent_attempt_id,
                                                       identity_request=identity_request)
            if created:
                self.pending.append(aid)
                self.condition.notify()
        view = self.runtime.read_attempt(aid)
        attempt = view["attempt"]
        return validate(obj("attempt_ref", attempt_id=aid, request_id=attempt["request_id"], status=attempt["status"]), "AttemptRef", "record_schema")

    def recompute(self, request):
        question = self.runtime.recompute_request(request)
        return self.submit(question, parent_attempt_id=request["source_attempt_id"], identity_request=request)

    def _work(self):
        while True:
            with self.condition:
                self.condition.wait_for(lambda: self.pending or self.stopping)
                if not self.pending:
                    return
                aid = self.pending.popleft()
                self.active = aid
            try:
                self.runtime.run_accepted(aid)
            except Exception as exc:
                # The runtime records ordinary attempt failures. A failed
                # scheduler/storage path stops new dispatch instead of retrying.
                with self.condition:
                    self.failed = exc.code if isinstance(exc, AppError) else "internal_error"
                    self.stopping = True
                    self.active = None
                    return
            with self.condition:
                self.active = None

    def close(self):
        with self.condition:
            self.stopping = True
            targets = list(self.pending) + ([self.active] if self.active else [])
            for aid in targets:
                try:
                    self.runtime.cancel(obj("cancel", operation_id=new_id("shutdown"), attempt_id=aid))
                except AppError as exc:
                    if exc.code != "already_terminal":
                        self.failed = exc.code
            self.condition.notify_all()
        self.thread.join(timeout=15)
        require(not self.thread.is_alive(), "worker_cleanup_unknown")
