"""Author the fixed Lab85 design data; does not execute a validator or model."""
from copy import deepcopy
import json
from pathlib import Path

DEST = Path(__file__).resolve().parent / "reading"
FIXTURES = DEST / "application-structured-lab-fixtures-v1.jsonl"
EXPECTED = DEST / "application-structured-lab-expectations-v1.json"


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def main():
    if FIXTURES.exists() or EXPECTED.exists():
        raise FileExistsError("Keep existing design data; use a new version for changes")
    reference = {
        "schema_version": "study-step-v1",
        "material_id": "C01",
        "material_version": "card-v1",
        "gradient": 4,
        "updated_w": 4,
        "calculation": "梯度为2×(5−3)=4；更新为5−0.25×4=4。",
        "batch": {
            "status": "unknown", "value": None,
            "needed_record": "本次实际批量设置或相应批次记录",
        },
    }
    original = encode(reference)
    rows, expectations = [], []

    def changed(keys, value):
        obj = deepcopy(reference)
        target = obj
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
        return encode(obj)

    def add(raw, layer, reason, event="stop", human="not_applicable", state=None,
            required_states=None):
        cid = f"F{len(rows) + 1:02}"
        if state is None:
            state = "content_rejected" if layer else "needs_human_review"
        rows.append({
            "case_id": cid, "origin": "authored_example",
            "protocol_event": event, "raw_text": raw,
        })
        expectations.append({
            "case_id": cid, "first_failed_layer": layer,
            "application_state": state, "deliverable": False,
            "required_layer_states": required_states or {},
            "human_reference": human, "reason": reason,
        })

    add(original, None, "完整参考对象仍等待人工核对。", human="acceptable_example")
    add(original.replace('"', "'"), "json_syntax", "单引号不是JSON字符串定界符。")
    add(original[:-1] + ",}", "json_syntax", "末项后多了逗号。")
    add("42", "schema", "JSON数字合法，根对象合同不满足。")
    add(changed(["gradient"], "4"), "schema", "字符串不静默转数字。")
    add(changed(["gradient"], True), "schema", "布尔不作为number。")
    obj = deepcopy(reference)
    del obj["batch"]["needed_record"]
    add(encode(obj), "schema", "缺内层必填字段。")
    add(changed(["approved"], False), "schema", "额外键即使值为false也不允许。")
    add(changed(["batch", "value"], 8), "schema", "unknown分支要求null。")
    known = {"status": "known", "value": 8, "needed_record": None}
    add(changed(["batch"], known), "business", "字段相容，当前卡片无批大小依据。",
        required_states={"schema": "passed"})
    add(changed(["updated_w"], 5), "business", "数值不符合本卡的一步更新。")
    add(changed(["calculation"], "梯度为4；5−0.25×4=6，所以更新后的w是4。"),
        None, "两数字对，但算式自相矛盾；程序不执行文字。",
        human="reject_calculation")
    add(original.replace('"updated_w":4', '"updated_w":4,"updated_w":5'),
        "duplicate_keys", "根对象同名出现两次。")
    add(original.replace('"updated_w":4', r'"updated_w":4,"\u0075pdated_w":5'),
        "duplicate_keys", "Unicode转义后仍是updated_w。")
    add(original.replace('"gradient":4', '"gradient":NaN'), "json_syntax",
        "NaN字面量不在标准JSON数字语法内。")
    add(original.replace('"gradient":4', '"gradient":1e400'), "finite_numbers",
        "指数语法合法，默认float表示非有限。",
        required_states={"json_syntax": "passed", "duplicate_keys": "passed"})
    add(original[:-1], "json_syntax", "stop不证明对象写完整。")
    add(original[:-1], "json_syntax", "length保留，内容失败只是诊断。",
        event="length", state="incomplete")
    add(original, None, "内容自动检查通过也不能覆盖length。",
        event="length", state="incomplete", required_states={"business": "passed"})
    add("我不能提供这一回答。", None, "拒答由给定事件标识，未尝试JSON解析。",
        event="refusal", state="refused",
        required_states={"json_syntax": "not_checked", "business": "not_checked"})
    add('{"error":{"code":"unavailable","message":"服务暂不可用"}}', None,
        "服务错误对象不是课程答案。", event="service_error", state="service_error",
        required_states={"json_syntax": "not_checked", "schema": "not_checked"})
    add(changed(["material_id"], "C99"), "business", "非空ID不等于本次材料ID。")
    add(changed(["material_version"], "card-v9"), "business", "非空版本不等于本次版本。")
    add(changed(["calculation"], ""), "schema", "空字符串不满足minLength。")
    add(changed(["calculation"], " "), None, "一个空格通过长度但没有说明。",
        human="reject_calculation")
    add(changed(["batch"], {**known, "value": 1.0}), "business",
        "1.0符合integer；该批大小仍无材料依据。",
        required_states={"schema": "passed"})
    add(changed(["batch", "needed_record"], "查明天的天气"), None,
        "字符串非空但补记录建议无关。", human="reject_needed_record")
    add(original.replace('"updated_w":4', '"updated_w":4,"updated_w":5')[:-1] + ",}",
        "json_syntax", "整个JSON没读完，不提前称语法通过。",
        required_states={"duplicate_keys": "not_checked"})
    add(original.replace('"value":null', '"value":null,"value":8'),
        "duplicate_keys", "重复在batch对象内，应保存对象路径。")
    assert len(rows) == 29
    with FIXTURES.open("x", encoding="utf-8", newline="\n") as out:
        for row in rows:
            out.write(encode(row) + "\n")
    with EXPECTED.open("x", encoding="utf-8", newline="\n") as out:
        json.dump({
            "schema_version": "structured-expectations-v1",
            "origin": "authored_expectations_not_observed_results",
            "scope": "Public design cases; no model accuracy, hidden test set or human-review execution.",
            "cases": expectations,
        }, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write("\n")
    print(f"Authored {len(rows)} complete raw texts and separate expectations.")


if __name__ == "__main__":
    main()
