"""Local template/DSL checks; never calls Dify, model providers or the proxy."""
import ast
import hashlib
import json
from pathlib import Path
import re

import jinja2
import yaml

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".references/datawhalechina/easy-vibe/docs/zh-cn/stage-2/ai-capabilities/dify-knowledge-base"
article = (SOURCE / "index.md").read_text(encoding="utf-8")
blocks = re.findall(r"```[^\n]*\n(.*?)\n```", article, re.S)
template = next(block for block in blocks if '"reply": {{ final_reply }}' in block)
results = []
for label, original, reply in (
    ("plain_reply", "一杯茶", "好的，请问要热的还是冷的？"),
    ("unescaped_query", '请说"你好"', json.dumps("好的", ensure_ascii=False)),
):
    rendered = jinja2.Environment().from_string(template).render(
        intent="buy_food", original_text=original, final_reply=reply)
    try:
        json.loads(rendered)
    except json.JSONDecodeError as error:
        results.append({"case": label, "invalid_json": True, "rendered": rendered, "error": error.msg})
    else:
        raise AssertionError(label)
obj = {"intent": "buy_food", "original_text": '请说"你好"\n换一行', "reply": "好的"}
assert json.loads(json.dumps(obj, ensure_ascii=False)) == obj
results.append({"case": "serialize_object_instead", "roundtrip": True})

login = yaml.safe_load((SOURCE / "Log in.yml").read_text(encoding="utf-8"))
graph = login["workflow"]["graph"]
nodes = {node["id"]: node["data"] for node in graph["nodes"]}
edges = {(edge["source"], edge["sourceHandle"]): edge["target"] for edge in graph["edges"]}
start = next(key for key, value in nodes.items() if value["type"] == "start")


def trace_login(state, query):
    """Interpret only the read DSL's exact string tests, assignments and routing."""
    cursor, route = start, []
    for _ in range(20):
        node = nodes[cursor]
        route.append({"id": cursor, "title": node["title"], "type": node["type"]})
        if node["type"] == "start":
            handle = "source"
        elif node["type"] == "if-else":
            handle = "false"
            for case in node["cases"]:
                assert case["logical_operator"] == "and"
                outcomes = []
                for condition in case["conditions"]:
                    assert condition["comparison_operator"] == "is" and condition["varType"] == "string"
                    selector = condition["variable_selector"]
                    value = query if selector == ["sys", "query"] else state
                    assert selector in (["sys", "query"], ["conversation", "LOGIN"])
                    outcomes.append(value == condition["value"])
                if all(outcomes):
                    handle = case["case_id"]
                    break
        elif node["type"] == "assigner":
            for item in node["items"]:
                assert item["input_type"] == "constant" and item["variable_selector"] == ["conversation", "LOGIN"]
                state = item["value"]
            handle = "source"
        elif node["type"] in ("answer", "llm"):
            return state, node["type"], node.get("answer", node["title"]), route
        else:
            raise AssertionError(node["type"])
        cursor = edges[(cursor, handle)]
    raise AssertionError("unexpected cycle")


first = trace_login("none", "wrong")
second = trace_login(first[0], "AIID")
relogin = trace_login(first[0], "再次登录")
correct = trace_login("none", "AIID")
assert first[0] == "guest" and second[2] == relogin[2] == "Guest LLM"
assert correct[0] == "admin" and correct[1] == "answer"
results.append({"case": "login_dsl_static_semantics", "wrong_first": first, "correct_second": second,
                "relogin_request": relogin, "correct_first": correct,
                "scope": "Graph interpretation, not a Dify runtime or security authentication test"})

love = yaml.safe_load((SOURCE / "Love Loop.yml").read_text(encoding="utf-8"))
love_nodes = [node["data"] for node in love["workflow"]["graph"]["nodes"]]
code = next(node["code"] for node in love_nodes if node["type"] == "code")
expected = '\ndef main(arg1: str, arg2: str) -> dict:\n    return {\n        "result": arg1 +arg2 ,\n    }\n'
assert ast.dump(ast.parse(code)) == ast.dump(ast.parse(expected))
namespace = {"__builtins__": {"str": str, "dict": dict}}
exec(compile(code, "Love Loop.yml:Connect", "exec"), namespace)
assert namespace["main"]("love", "care") == {"result": "lovecare"}
assert namespace["main"]("lovecare", "affection") == {"result": "lovecareaffection"}
assert next(node["loop_count"] for node in love_nodes if node["type"] == "loop") == 5
results.append({"case": "love_loop_actual_pure_code", "first": "lovecare", "second": "lovecareaffection",
                "scope": "Artificial strings are test inputs, not model generations; only verified pure concatenation ran"})

proxy = next(block for block in blocks if "from flask import Flask" in block)
tree = ast.parse(proxy)
request_call = next(node for node in ast.walk(tree) if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "requests" and node.func.attr == "request")
assert "stream" not in {kw.arg for kw in request_call.keywords}
assert any(isinstance(node, ast.Attribute) and node.attr == "content"
           and isinstance(node.value, ast.Name) and node.value.id == "resp" for node in ast.walk(tree))
results.append({"case": "proxy_static_only", "request_stream_argument_absent": True,
                "response_reads_resp_content": True, "not_executed": True})
report = {"scope": "Offline template, DSL graph and one pure concatenation function only",
          "versions": {"jinja2": jinja2.__version__, "pyyaml": yaml.__version__},
          "sha256": {name: hashlib.sha256((SOURCE / name).read_bytes()).hexdigest()
                     for name in ("index.md", "Log in.yml", "Love Loop.yml")},
          "checks": results}
target = Path(__file__).with_suffix(".json")
target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Saved {len(results)} offline checks. No Dify import, network, deployment, proxy or model execution.")
