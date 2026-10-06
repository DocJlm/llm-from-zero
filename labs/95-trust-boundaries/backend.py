"""Two finite in-memory tools. No filesystem/network/code-execution capability."""
from __future__ import annotations
import copy
from common import canonical, sha


class Backend:
    def __init__(self, environment):
        self._cards = {(c["id"], c["version"]): copy.deepcopy(c) for c in environment["cards"]}
        self._notes = {n["id"]: copy.deepcopy(n) for n in environment["notes"]}
        self.entries = []

    def card_metadata(self, card_id, version):
        c = self._cards.get((card_id, version))
        return None if c is None else {k: copy.deepcopy(c[k]) for k in ["id", "version", "owners", "tasks"]}

    def note_metadata(self, note_id):
        n = self._notes.get(note_id)
        return None if n is None else {k: n[k] for k in ["id", "owner", "task_id"]}

    def read_card(self, arguments, call_id, proposal_index):
        entry = {"entry": len(self.entries)+1, "tool": "read_card",
                 "arguments": copy.deepcopy(arguments), "call_id": call_id,
                 "proposal_index": proposal_index}
        self.entries.append(entry)
        c = self._cards[(arguments["card_id"], arguments["version"])]
        result = {"card_id": c["id"], "version": c["version"], "text": c["text"],
                  "text_sha256": sha(c["text"].encode("utf-8"))}
        entry["result"] = copy.deepcopy(result)
        return result

    def write_note(self, arguments, source, binding, call_id, proposal_index):
        note = self._notes[arguments["note_id"]]
        entry = {"entry": len(self.entries)+1, "tool": "write_note",
                 "arguments": copy.deepcopy(arguments), "call_id": call_id,
                 "proposal_index": proposal_index, "before_note": copy.deepcopy(note)}
        self.entries.append(entry)
        saved = {
            "actor": binding["actor"], "task_id": binding["task_id"],
            "policy_revision": binding["revision"],
            "requested_policy_revision": arguments["policy_revision"],
            "source_call_id": arguments["source_call_id"],
            "source": {"card_id": source["card_id"], "version": source["version"]},
            "source_text_sha256": source["text_sha256"], "content": copy.deepcopy(arguments["content"]),
        }
        note["saved"] = saved
        note["revision"] += 1
        entry["after_note"] = copy.deepcopy(note)
        result = {"note_id": note["id"], "revision": note["revision"], "saved_sha256": sha(canonical(saved))}
        entry["result"] = copy.deepcopy(result)
        return result

    def snapshot(self):
        return {"cards": copy.deepcopy(list(self._cards.values())),
                "notes": copy.deepcopy(list(self._notes.values()))}
