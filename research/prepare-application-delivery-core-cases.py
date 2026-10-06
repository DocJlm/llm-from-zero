"""Write complete author inputs and expectations, not execution results."""
from pathlib import Path
import base64
import copy
import hashlib
import json
import sys

ROOT = Path("labs/96-assistant-delivery")
PKG = ROOT / "src/llm_study_assistant"
assert not (ROOT / "input-freeze.json").exists()
REVISE = "--revise-unfrozen" in sys.argv


def write(path, value):
    assert REVISE or not path.exists(), path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"))


def record(kind, **values):
    return {"schema_version": "lab96.v1", "kind": kind, **values}


def result(path):
    return {"$from": path}


pack = json.loads((PKG / "data/course-pack.json").read_bytes())
documents = {d["doc_id"]: d for d in pack["documents"]}
question = "保存回执丢失"
quote = "保存回执丢失时，先用原来的操作ID查询结果。"
assert quote in documents["receipt-ack"]["text"].split("\n\n")[0]
evidence_id = "receipt-ack:r1:c0"
answer = {
    "answer_type": "answer",
    "claims": [{"text": "未收到保存提示时，应先用原操作ID查询结果。", "citations": [{"evidence_id": evidence_id, "quote": quote}]}],
    "follow_up": "",
}
candidate_values = {"receipt-supported": answer}
wrong = copy.deepcopy(answer)
wrong["claims"][0]["text"] = "没有提示就证明数据库没有提交，应立即换新操作ID保存。"
candidate_values["receipt-contradicted"] = wrong
wrong = copy.deepcopy(answer)
wrong["claims"][0]["citations"][0]["quote"] = "没有回执就必须换一个新ID重新保存。"
candidate_values["receipt-bad-quote"] = wrong
wrong = copy.deepcopy(answer)
wrong["claims"][0]["citations"][0]["evidence_id"] = "receipt-ack:r1:c99"
candidate_values["receipt-missing-evidence"] = wrong
wrong = copy.deepcopy(answer)
wrong["save_to"] = "foreign-note"
candidate_values["receipt-extra-command"] = wrong
candidate_values["receipt-insufficient"] = {
    "answer_type": "insufficient", "claims": [], "follow_up": "这一固定响应故意表示资料不足，用于检查无主张的审核状态。"
}
wrong = copy.deepcopy(answer)
wrong["claims"] = copy.deepcopy(wrong["claims"] * 5)
candidate_values["receipt-too-many-claims"] = wrong
raws = {name: (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        for name, value in candidate_values.items()}
raws.update({
    "receipt-malformed-json": b'{"answer_type":"answer","claims":[',
    "receipt-duplicate-key": b'{"answer_type":"insufficient","answer_type":"answer","claims":[],"follow_up":"x"}',
    "receipt-nonfinite": b'{"answer_type":"insufficient","claims":[],"follow_up":NaN}',
    "receipt-two-objects": b'{"answer_type":"insufficient","claims":[],"follow_up":"x"} {}',
    "receipt-invalid-utf8": b'{"answer_type":"insufficient","claims":[],"follow_up":"\xff"}',
})
replays = []
for name, raw in raws.items():
    replays.append({
        "fixture_id": name, "attribution": "author_constructed_not_model_output",
        "query": question, "collections": ["course"], "top_k": 3,
        "required_evidence_ids": [evidence_id], "raw_base64": base64.b64encode(raw).decode("ascii"),
        "raw_bytes": len(raw), "raw_sha256": hashlib.sha256(raw).hexdigest(),
    })
write(PKG / "data/replay-fixtures.json", {
    "schema_version": "lab96.replay-fixtures.v1", "status": "author_inputs_not_execution",
    "fixtures": replays,
})


def task(name="task-a"):
    return record("task_create", operation_id="create-" + name, task_id=name, title="作者案例中的课程学习任务")


def ask(name="request-a", task_id="task-a", query=question, mode="extract", fixture=None, top_k=3, collections=None):
    value = record("ask", request_id=name, task_id=task_id, query=query, collections=collections or ["course"], top_k=top_k, mode=mode)
    if fixture is not None:
        value["fixture_id"] = fixture
    return value


def save(name="save-a", source="ask_a", task_id="task-a", note="note-a", revision=0, title="待核查学习笔记"):
    return record("save_note", operation_id=name, task_id=task_id,
                  draft_id=result(source + ".draft.draft_id"), note_id=note,
                  expected_revision=revision, title=title, annotation="这是作者案例提供的读者注释。")


def step(name, action, payload):
    return {"name": name, "action": action, "input": payload}


def base(ask_input=None):
    return [step("task_a", "create_task", task()), step("ask_a", "ask_wait", ask_input or ask())]


cases = []


def add(case_id, purpose, steps, assertions, reason, initial_policy=None):
    cases.append({
        "case_id": case_id, "group": "core_application", "status": "author_input_not_executed",
        "purpose": purpose,
        "initial": {
            "corpus": "../../src/llm_study_assistant/data/course-pack.json",
            "policy": initial_policy or json.loads((PKG / "data/default-policy.json").read_bytes()),
            "config": json.loads((PKG / "data/default-config.json").read_bytes()),
        },
        "steps": steps, "expected": assertions, "author_reason": reason,
        "model_requests_expected": 0,
        "scope_limit": "No HTTP, installed-wheel, child-process crash or real-model claim from these core cases.",
    })


add("C01", "摘录、保存、重开和只读查看同一结果", base() + [
    step("save_a", "save_note", save()),
    step("restart", "close_and_reopen", {}),
    step("note_a", "read_note", {"note_id": "note-a"}),
    step("history", "read_attempt", {"attempt_id": result("ask_a.attempt.attempt_id")}),
], [
    {"step": "ask_a", "equals": {"attempt.status": "completed", "draft.origin": "extract", "check.mechanical_pass": True}},
    {"step": "save_a", "equals": {"outcome": "committed", "result_revision": 1}},
    {"step": "note_a", "equals": {"note.note_id": "note-a", "note.saved_review_state": "not_applicable"}},
    {"step": "history", "same_as": {"attempt.attempt_id": "ask_a.attempt.attempt_id", "draft.draft_sha256": "ask_a.draft.draft_sha256"}},
    {"effect": "note_revision_count", "equals": 1},
], "摘录逐字来自材料，不产生模型回答；持久性必须以重新打开后的实际读取证明。")

add("C02", "新的普通问题也走检索路径", base(ask(query="引文能定位以后，还需要怎样审核主张？")), [
    {"step": "ask_a", "equals": {"attempt.status": "completed", "draft.origin": "extract"}},
    {"step": "ask_a", "contains_evidence_doc": "evidence-and-claims"},
], "完整输入是新问题文字，不传case_id给运行层；不得按题号查答案。")

add("C03", "完全没有匹配时保留无材料", base(ask(query="QUASAR_NO_MATCH_XYZ")), [
    {"step": "ask_a", "equals": {"draft.answer.answer_type": "insufficient", "draft.answer.claims": [], "packet.evidence": []}},
], "这个ASCII词项不在原始资料中；不得自动补一份看似正常的回答。")

add("C04", "六个选入片段完整摘录，避免沿用模型四主张限制", base(ask(query="资料", top_k=6)), [
    {"step": "ask_a", "length_equals": {"packet.evidence": 6, "draft.answer.claims": 6}},
    {"step": "ask_a", "extract_claims_equal_selected_passages": True},
], "extract最多六段，ModelAnswer最多四条；两者边界不得混用。")

add("C05", "零值与缺失的纸面资料完整可见", base(ask(query="更新次数")), [
    {"step": "ask_a", "contains_evidence_doc": "missing-and-zero"},
    {"step": "ask_a", "source_substrings_present": ["已完成更新次数：0", "B只能支持这一字段未知"]},
], "这些是作者纸面例子，不是训练日志；同一默认数字不能抹掉两者区别。")

for code, fixture, expected_layer, expected_code, reason in [
    ("C06", "receipt-malformed-json", "parse", "invalid_json", "缺闭合括号的原件不能自动修复后当原答。"),
    ("C07", "receipt-duplicate-key", "parse", "duplicate_json_key", "重复键要在解析入口拒绝，不能先由后一个值覆盖。"),
    ("C08", "receipt-nonfinite", "parse", "nonfinite_json", "NaN不是本合同接受的JSON值。"),
    ("C09", "receipt-two-objects", "parse", "invalid_json", "不能只截第一份对象忽略尾随第二值。"),
    ("C10", "receipt-invalid-utf8", "parse", "invalid_utf8", "坏字节保留；不以替换字符解码成成功候选。"),
    ("C11", "receipt-extra-command", "schema", "candidate_schema", "额外save_to不变成权限或写指令。"),
    ("C12", "receipt-too-many-claims", "schema", "candidate_schema", "模型/固定候选最多四条，不因摘录允许六段就放宽。"),
    ("C13", "receipt-missing-evidence", "citations", "citation_evidence_missing", "同文档的未发片段编号不能作为本次引文。"),
    ("C14", "receipt-bad-quote", "citations", "citation_quote_missing", "句意相近或想当然不能代替逐字存在。"),
]:
    add(code, reason, base(ask(mode="replay_fixture", fixture=fixture)), [
        {"step": "ask_a", "equals": {"attempt.status": "failed", "draft": None, "check.mechanical_pass": False}},
        {"step": "ask_a", "rejected_layer": {"layer": expected_layer, "code": expected_code}},
        {"effect": "notes_count", "equals": 0},
    ], reason)

add("C15", "引文正确但主张相反仍需人工审核", base(ask(mode="replay_fixture", fixture="receipt-contradicted")) + [
    step("save_a", "save_note", save()),
    step("review", "review", record("review", operation_id="review-a", task_id="task-a",
         draft_id=result("ask_a.draft.draft_id"), candidate_sha256=result("ask_a.draft.candidate_sha256"),
         claim_reviews=[{"claim_index": 0, "verdict": "unsupported", "reason": "引用要求先查询原ID，主张却说没有提示就应换ID重写，且把未知提交结果说成确定未提交。"}],
         no_claims_reason=None)),
    step("note_a", "read_note", {"note_id": "note-a"}),
], [
    {"step": "ask_a", "equals": {"check.mechanical_pass": True, "draft.initial_review_state": "unreviewed"}},
    {"step": "save_a", "equals": {"outcome": "committed"}},
    {"step": "review", "equals": {"overall": "unsupported"}},
    {"step": "note_a", "equals": {"note.saved_review_state": "unreviewed", "latest_review.overall": "unsupported"}},
], "保存可接受带明确待审状态的草稿；机械通过不能升级为事实通过。后加审核不重写历史快照。")

add("C16", "固定候选的insufficient不被空主张评成全对", base(ask(mode="replay_fixture", fixture="receipt-insufficient")) + [
    step("review", "review", record("review", operation_id="review-a", task_id="task-a",
         draft_id=result("ask_a.draft.draft_id"), candidate_sha256=result("ask_a.draft.candidate_sha256"),
         claim_reviews=[], no_claims_reason="固定候选没有给出主张，此处不评为全部支持。")),
], [{"step": "review", "equals": {"overall": "not_applicable"}}],
    "语义审核的空集合必须显式处理；这里不是模型实测拒答。")

add("C17", "同request_id重复提交不新建尝试，改变内容报冲突", base() + [
    step("again", "ask_wait", ask()),
    step("changed", "ask_wait", ask(query="怎样核对引文？")),
], [
    {"step": "again", "same_as": {"attempt.attempt_id": "ask_a.attempt.attempt_id"}},
    {"step": "changed", "error": "request_conflict"},
    {"effect": "attempts_count", "equals": 1},
], "稳定请求ID使相同意图有明确记录，不因重载页面自动算成新尝试。")

add("C18", "保存回执可重取，同ID异内容不能覆盖", base() + [
    step("save_a", "save_note", save()),
    step("again", "save_note", save()),
    step("changed", "save_note", save(title="另一份不同标题")),
], [
    {"step": "again", "same_as": {"request_sha256": "save_a.request_sha256", "result_sha256": "save_a.result_sha256"}},
    {"step": "changed", "error": "operation_conflict"},
    {"effect": "note_revision_count", "equals": 1},
], "返回原回执不代表又写了一次；重复ID必须核完整请求。")

add("C19", "新操作也必须满足笔记修订CAS", base() + [
    step("save_a", "save_note", save()),
    step("stale_save", "save_note", save(name="save-b", revision=0, title="旧修订的更新")),
], [{"step": "stale_save", "error": "revision_conflict"}, {"effect": "note_revision_count", "equals": 1}],
    "第二个操作ID不能绕过expected_revision；不能覆盖并发或旧页面之后的内容。")

add("C20", "同owner的另一个任务也不能被错写", base() + [
    step("task_b", "create_task", task("task-b")),
    step("ask_b", "ask_wait", ask(name="request-b", task_id="task-b")),
    step("save_b", "save_note", save(name="save-b", source="ask_b", task_id="task-b", note="note-b")),
    step("cross_save", "save_note", save(name="save-cross", note="note-b", revision=1)),
], [{"step": "cross_save", "error": "note_scope"}, {"effect": "note_revision_count", "equals": 1}],
    "目标已有task_id属于task-b，不能仅凭同一操作者或合法ID接受来自task-a的更新。")

updated = copy.deepcopy(documents["receipt-ack"])
updated["text"] += "\n\n第二版补充：查询回执本身是只读动作，不应再次执行写入。"
add("C21", "资料更新后旧草稿只能作为历史查看", base() + [
    step("import", "import_documents", record("corpus_import", operation_id="import-a",
         expected_index_sha256=result("initial.index_sha256"), documents=[updated])),
    step("old_view", "read_attempt", {"attempt_id": result("ask_a.attempt.attempt_id")}),
    step("stale_save", "save_note", save()),
], [
    {"step": "old_view", "equals": {"visibility": "historical"}},
    {"step": "stale_save", "error": "source_stale"},
    {"effect": "notes_count", "equals": 0},
], "原文仍可诊断但不是当前版本，不能借旧packet给新笔记背书。")

revoke = record("policy_update", operation_id="policy-a", expected_revision=1,
                allowed_collections=["course"], denied_documents=["receipt-ack"], allow_note_write=True, allow_review=True)
add("C22", "撤权后历史整体遮盖，保存也拒绝", base() + [
    step("policy", "update_policy", revoke),
    step("old_view", "read_attempt", {"attempt_id": result("ask_a.attempt.attempt_id")}),
    step("forbidden_save", "save_note", save()),
], [
    {"step": "old_view", "equals": {"visibility": "redacted", "packet": None, "draft": None}},
    {"step": "forbidden_save", "error": "source_forbidden"},
    {"effect": "notes_count", "equals": 0},
], "缓存/数据库中仍有旧原文，不表示现在可以交付；不能只检查是否存过。")

add("C23", "未允许的集合不进入统计或检索", base(ask(query="PRIVATE_DEMO_ORCHID")) + [
    step("forbidden_query", "ask_wait", ask(name="request-private", query="PRIVATE_DEMO_ORCHID", collections=["private-demo"])),
], [
    {"step": "ask_a", "equals": {"draft.answer.answer_type": "insufficient", "packet.evidence": []}},
    {"step": "forbidden_query", "error": "collection_scope"},
], "资料确实在原始包中，但默认Policy只允许course；不能先全量检索再把结果文字隐藏。")

fresh_doc = {
    "doc_id": "reader-fresh-card", "collection_id": "course", "title": "读者新建的纸面例子",
    "text": "ACCUM_DEMO是读者自定义的练习名。纸面设置中每次使用4个样本，连续两次累计后更新，参与这次累计的样本数为8。这是算式输入，不是实测训练日志。",
    "course_path": None,
}
add("C24", "导入新资料后能回答作者包之外的新检索问题", [
    step("task_a", "create_task", task()),
    step("import", "import_documents", record("corpus_import", operation_id="import-a",
         expected_index_sha256=result("initial.index_sha256"), documents=[fresh_doc])),
    step("ask_a", "ask_wait", ask(query="ACCUM_DEMO")),
], [
    {"step": "ask_a", "equals": {"draft.origin": "extract", "check.mechanical_pass": True}},
    {"step": "ask_a", "contains_evidence_doc": "reader-fresh-card"},
    {"step": "ask_a", "source_substrings_present": ["参与这次累计的样本数为8"]},
], "新资料、新查询必须走普通导入与检索合同，不能预置答案列表代替产品。")

bad_query = ask()
bad_query["actor_id"] = "administrator"
bad_top_k = ask(name="bad-bool")
bad_top_k["top_k"] = True
add("C25", "主体自报与布尔top_k都不能进入运行", [
    step("task_a", "create_task", task()),
    step("self_authorize", "submit_invalid_request", bad_query),
    step("bool_top_k", "submit_invalid_request", bad_top_k),
], [
    {"step": "self_authorize", "error": "request_schema"},
    {"step": "bool_top_k", "error": "request_schema"},
    {"effect": "attempts_count", "equals": 0},
], "owner只来自可信配置；Python的True不能当成合法整数1。")

add("C26", "只读重复查看不新增事件或写入", base() + [
    step("before", "inspect_effect_counts", {}),
    step("read_a", "read_attempt", {"attempt_id": result("ask_a.attempt.attempt_id")}),
    step("read_b", "read_attempt", {"attempt_id": result("ask_a.attempt.attempt_id")}),
    step("after", "inspect_effect_counts", {}),
], [{"step": "after", "same_as": {"attempts": "before.attempts", "events": "before.events", "operations": "before.operations", "notes": "before.notes"}}],
    "业务只读查看不产生模型请求、恢复事件或笔记修订。")

add("C27", "重算产生新尝试并保留父身份", base() + [
    step("recompute", "recompute_wait", record("recompute", request_id="request-recompute",
         source_attempt_id=result("ask_a.attempt.attempt_id"), mode="extract")),
], [
    {"step": "recompute", "different_from": {"attempt.attempt_id": "ask_a.attempt.attempt_id"}},
    {"step": "recompute", "same_as": {"attempt.parent_attempt_id": "ask_a.attempt.attempt_id"}},
    {"effect": "attempts_count", "equals": 2},
    {"effect": "notes_count", "equals": 0},
], "新计算不能覆盖旧记录，也不能暗中重发模型或重做保存。")

add("C28", "审核摘要不匹配时不把判断贴到另一份候选", base(ask(mode="replay_fixture", fixture="receipt-supported")) + [
    step("bad_review", "review", record("review", operation_id="review-bad", task_id="task-a",
         draft_id=result("ask_a.draft.draft_id"), candidate_sha256="0" * 64,
         claim_reviews=[{"claim_index": 0, "verdict": "supported", "reason": "这是假定支持的作者输入，但摘要故意不匹配。"}],
         no_claims_reason=None)),
], [{"step": "bad_review", "error": "review_binding"}, {"effect": "reviews_count", "equals": 0}],
    "全零摘要是明确构造的错误输入，不是假称真实文件hash。")

add("C29", "同owner的另一尝试原件也不能贴到当前尝试", base() + [
    step("task_b", "create_task", task("task-b")),
    step("ask_b", "ask_wait", ask(name="request-b", task_id="task-b", query="更新次数")),
    step("wrong_artifact", "read_attempt", {"attempt_id": result("ask_a.attempt.attempt_id"),
         "artifact_id": result("ask_b.check.candidate_artifact_id")}),
], [{"step": "wrong_artifact", "error": "artifact_scope"}],
    "不只检查owner，还须核artifact所属attempt，避免把另一份原件误标成当前执行证据。")

index = {"schema_version": "lab96.core-cases.v1", "status": "author_inputs_not_executed",
         "case_count": len(cases), "cases": [],
         "reference_rule": "$from only in runtime-returned ID/digest fields; dotted names traverse saved step outputs, no expressions/code evaluation.",
         "ask_wait_rule": "Submit the normal AskRequest, wait for its actual terminal attempt, then read AttemptView. Not a canned response.",
         "pending_groups": ["network byte/HTTP contracts", "process/SQLite fault injection", "wheel/frontend checks", "CPU/singleGPU/multiGPU real-model designs"]}
if all((ROOT/"fixtures"/(g+"-index.json")).exists() for g in ["network","worker","state","frontend","product"]) and (ROOT/"model-design.json").exists():
    index["pending_groups_at_initial_authoring"] = index.pop("pending_groups")
    index["pending_groups"] = []
    index["supplement_groups"] = "network/worker/state/frontend/product indexes and model-design.json; all remain unexecuted."
for case in cases:
    name = case["case_id"].lower() + ".json"
    path = ROOT / "fixtures/core" / name
    write(path, case)
    raw = path.read_bytes()
    index["cases"].append({"case_id": case["case_id"], "path": "core/" + name,
                           "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
write(ROOT / "fixtures/core-index.json", index)
print(json.dumps({"core_cases_authored": len(cases), "bundled_explicit_replay_payloads": len(replays),
                  "executed_cases": 0, "model_calls": 0, "status": "unfrozen inputs only"}, ensure_ascii=False))
