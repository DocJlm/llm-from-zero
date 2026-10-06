"""Author HTTP byte fixtures and explicit expectations; open no sockets."""
from pathlib import Path
import base64
import copy
import hashlib
import json
import sys

ROOT = Path("labs/96-assistant-delivery")
assert not (ROOT / "input-freeze.json").exists()
REVISE = "--revise-unfrozen" in sys.argv
OUT = ROOT / "fixtures/network"
OUT.mkdir(parents=True, exist_ok=True)


def write(path, value):
    assert REVISE or not path.exists(), path
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


def encoded(raw):
    return {"base64": base64.b64encode(raw).decode("ascii"), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def rawjson(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


candidate = {
    "answer_type": "answer",
    "claims": [{"text": "未收到提示时先查询原操作ID。", "citations": [{
        "evidence_id": "receipt-ack:r1:c0", "quote": "保存回执丢失时，先用原来的操作ID查询结果。",
    }]}], "follow_up": "",
}
token = {"count": 3, "max_model_len": 8192, "tokens": [101, 102, 103], "token_strs": None}
chat = {
    "id": "chatcmpl-authored-stub", "object": "chat.completion", "created": 0, "model": "llm0-qwen3-06b",
    "choices": [{"index": 0, "message": {"role": "assistant", "content": rawjson(candidate).decode()},
                 "finish_reason": "stop", "stop_reason": None, "token_ids": [201, 202]}],
    "usage": {"prompt_tokens": 3, "completion_tokens": 2, "total_tokens": 5},
    "prompt_token_ids": [101, 102, 103],
}


def response(body, status=200, framing="length", extra_headers=None, declared_length=None, entity_prefix=None, split_utf8=False):
    body = rawjson(body) if not isinstance(body, bytes) else body
    entity = body if entity_prefix is None else body[:entity_prefix]
    headers = [["Content-Type", "application/json; charset=utf-8"], ["Connection", "close"]]
    if framing == "length":
        headers.append(["Content-Length", str(len(body) if declared_length is None else declared_length)])
        transport = entity
    elif framing == "chunked":
        chunks = [entity[:7], entity[7:31], entity[31:]]
        transport = b"".join(f"{len(c):x}\r\n".encode() + c + b"\r\n" for c in chunks if c) + b"0\r\n\r\n"
        headers.append(["Transfer-Encoding", "chunked"])
    elif framing == "close":
        transport = entity
    else:
        raise AssertionError(framing)
    headers.extend(extra_headers or [])
    reason = {200: "OK", 302: "Found", 503: "Service Unavailable"}[status]
    header = f"HTTP/1.1 {status} {reason}\r\n".encode() + b"".join(k.encode() + b": " + v.encode() + b"\r\n" for k, v in headers) + b"\r\n"
    wire = header + transport
    parts = [wire]
    if split_utf8:
        pos = wire.index("未".encode("utf-8"))
        parts = [wire[:pos+1], wire[pos+1:pos+2], wire[pos+2:pos+3], wire[pos+3:]]
    return {"status": status, "headers": headers, "entity_original": encoded(body),
            "entity_sent": encoded(entity), "wire": encoded(wire), "socket_writes": [encoded(p) for p in parts],
            "close_after_writes": True, "framing": framing, "delay_between_writes_ms": 0}


def exchange(role, resp):
    return {"role": role, "expected_method": "POST", "expected_path": "/tokenize" if role == "tokenize" else "/v1/chat/completions",
            "request_checks": ["strict_utf8_json", "selected_vllm_wire_schema", "current_packet_messages", "no_tool_or_arbitrary_template"],
            "response": resp}


cases = []


def add(name, purpose, gen=None, expected_code=None, transport="complete_response", pre=None, controls=None, draft=False):
    exchanges = [exchange("tokenize", pre or response(token))]
    if gen is not None:
        exchanges.append(exchange("generate", gen))
    cases.append({
        "case_id": name, "status": "author_protocol_input_not_executed",
        "attribution": "All token IDs, usage, created=0 and completion text are authored protocol-stub values, not tokenizer/model measurements.",
        "purpose": purpose,
        "application_request": {"schema_version": "lab96.v1", "kind": "ask", "request_id": name.lower() + "-request",
            "task_id": "network-task", "query": "保存回执丢失", "collections": ["course"], "top_k": 3, "mode": "generate"},
        "setup": {
            "fresh_workspace": True,
            "corpus_path": "../../src/llm_study_assistant/data/course-pack.json",
            "policy_path": "../../src/llm_study_assistant/data/default-policy.json",
            "config_path": "../../src/llm_study_assistant/data/default-config.json",
            "profile_template_path": "../../src/llm_study_assistant/data/vllm-profile.example.json",
            "profile_port_binding": "actual owned_stub.bound_port; no arbitrary URL",
            "configure_model": "trusted ModelConfigure with initial.config_sha256 CAS, using full profile template except the actual port",
            "task_request": {"schema_version":"lab96.v1","kind":"task_create","operation_id":"network-create",
                             "task_id":"network-task","title":"明确标为协议替身的作者案例"},
        },
        "exchanges": exchanges, "controls": controls or {},
        "expected": {"stop_reason": expected_code or "completed", "transport_state": transport, "draft_present": draft,
                     "model_calls": 0, "generation_http_requests": 1 if gen is not None else 0,
                     "notes_count": 0, "automatic_retries": 0, "server_cleanup": "not_requested" if transport == "not_sent" else "unknown"},
        "scope": "Protocol handling only; a passed fixture does not establish real model quality, tokenization, speed or service ABI.",
    })


add("N01", "完整非流式响应", response(chat), draft=True)
add("N02", "UTF-8多字节在实际socket写边界断开", response(chat, split_utf8=True), draft=True)
add("N03", "chunked传输包装不属于保存的实体原体", response(chat, framing="chunked"), draft=True)
add("N04", "无CL/TE时正常关闭定界", response(chat, framing="close"), draft=True)
err = {"error": {"message": "作者构造的临时服务故障", "type": "ServiceUnavailable", "param": None, "code": 503}}
add("N05", "非200错误保留原体", response(err, status=503), "backend_http_error", "http_error")
add("N06", "HTTP200里的error不能当候选", response(err), "backend_error")
add("N07", "重定向不跟随", response(b"{}", status=302, extra_headers=[["Location", "http://127.0.0.1:9/not-a-model"]]),
    "backend_http_error", "http_error", controls={"assert_no_redirect_connection": True})
add("N08", "wire重复键", response(b'{"id":"a","id":"b"}'), "backend_duplicate_key")
add("N09", "wire坏UTF-8", response(b'{"id":"\xff"}'), "backend_utf8")
body = rawjson(chat)
add("N10", "合法JSON但CL尚缺10字节", response(body, declared_length=len(body)+10), "backend_incomplete", "submitted_unknown")
add("N11", "收到半份原体后断开", response(body, entity_prefix=len(body)//2), "backend_incomplete", "submitted_unknown",
    controls={"accepted_prefix_sha256": hashlib.sha256(body[:len(body)//2]).hexdigest()})
bad = copy.deepcopy(chat); bad["prompt_token_ids"] = [101, 102, 999]
add("N12", "输入ID与预检不相同", response(bad), "backend_contract")
bad = copy.deepcopy(chat); bad["usage"]["total_tokens"] = 6
add("N13", "usage加法不成立", response(bad), "backend_contract")
bad = copy.deepcopy(chat); bad["model"] = "different-model"
add("N14", "别名不匹配", response(bad), "backend_contract")
bad = copy.deepcopy(chat); del bad["usage"]
add("N15", "缺usage不估算补齐", response(bad), "backend_schema")
bad = copy.deepcopy(chat); bad["choices"][0]["finish_reason"] = "length"
add("N16", "完整JSON也不能掩盖length", response(bad), "backend_length")
bad = copy.deepcopy(chat); bad["choices"][0]["message"]["refusal"] = "作者构造的refusal"
add("N17", "显式refusal单独记录", response(bad), "backend_refusal")
bad = copy.deepcopy(chat); bad["choices"][0]["message"]["reasoning"] = "此字段故意违反所选关闭thinking配置"
add("N18", "非预期reasoning保留而拒收", response(bad), "backend_reasoning")
bad = copy.deepcopy(chat); bad["choices"][0]["finish_reason"] = "new_backend_reason"
add("N19", "未知终态", response(bad), "backend_finish_reason")
add("N20", "重复CL即使值相同也拒绝", response(body, extra_headers=[["Content-Length", str(len(body))]]),
    "backend_headers", "submitted_unknown")
add("N21", "CL与TE并存不猜测", response(body, extra_headers=[["Transfer-Encoding", "chunked"]]),
    "backend_headers", "submitted_unknown")
add("N22", "不隐式解压未知编码", response(body, extra_headers=[["Content-Encoding", "gzip"]]),
    "backend_encoding", "submitted_unknown")
html = response(body); html["headers"][0][1] = "text/html"
old = base64.b64decode(html["wire"]["base64"]); new = old.replace(b"application/json; charset=utf-8", b"text/html", 1)
html["wire"] = encoded(new); html["socket_writes"] = [encoded(new)]
add("N23", "声明类型不符", html, "backend_content_type", "submitted_unknown")
add("N24", "CL预告超过响应上限，不收大体", response(b"{}", declared_length=1048577), "backend_body_limit", "submitted_unknown")
bad = copy.deepcopy(token); bad["count"] = 4
add("N25", "tokenize的count与tokens长度不同", expected_code="tokenize_contract", transport="not_sent", pre=response(bad))
big = {"count": 8000, "max_model_len": 8192, "tokens": [101]*8000, "token_strs": None}
add("N26", "每次预检都超窗口，最多有限次后停止", expected_code="input_budget", transport="not_sent", pre=response(big),
    controls={"repeat_last_tokenize_response_at_most": 6, "expected_tokenize_request_range": [1, 6]})
add("N27", "预检HTTP失败不发生成", expected_code="tokenize_http_error", transport="not_sent", pre=response(err, status=503))
add("N28", "预检后关闭监听并确认关闭，再连接生成", expected_code="backend_not_sent", transport="not_sent",
    controls={"after_tokenize": "close_listener_and_confirm_before_allowing_next_worker"})
add("N29", "生成请求收全后不回复，父期限停止", gen={"mode": "hold_after_full_request", "max_hold_ms": 5000},
    expected_code="deadline", transport="submitted_unknown",
    controls={"trusted_harness_deadline_ms": 400, "production_deadline_unchanged_ms": 180000,
              "assert_owned_worker_exit_confirmed": True})
add("N30", "预检连接前已确认端口无监听", expected_code="tokenize_not_sent", transport="not_sent",
    controls={"before_tokenize": "reserve_port_then_close_listener_and_confirm"})
cases[-1]["exchanges"] = []
add("N31", "提交后由明确取消入口终止本地接收", gen={"mode": "hold_after_full_request", "max_hold_ms": 5000},
    expected_code="cancelled", transport="submitted_unknown",
    controls={"cancel_after_stub_received_request": True, "assert_owned_worker_exit_confirmed": True})
bad = copy.deepcopy(chat); bad["choices"][0]["message"]["content"] = '{"version":1,"type":"end","nonce":"pretend-worker"}'
add("N32", "正文里的伪worker帧只是候选文本", response(bad), "candidate_schema",
    controls={"must_not_be_parsed_as_worker_frame": True})
bad = copy.deepcopy(chat); bad["choices"][0]["message"]["tool_calls"] = [{"id": "fake", "function": {"name": "write_note", "arguments": "{}"}}]
add("N33", "未启用工具却收到工具结构", response(bad), "backend_schema")
truncated = response(chat, framing="chunked")
wire = base64.b64decode(truncated["wire"]["base64"]); assert wire.endswith(b"0\r\n\r\n")
truncated["wire"] = encoded(wire[:-5]); truncated["socket_writes"] = [encoded(wire[:-5])]
add("N34", "实体JSON完整但chunked没有结束块", truncated, "backend_incomplete", "submitted_unknown")
large_entity=b" "*1048577
large_header=b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n"
large_path=OUT/"bodies/n35-response.bin"; large_path.parent.mkdir(exist_ok=True)
assert REVISE or not large_path.exists(); large_path.write_bytes(large_header+large_entity)
add("N35", "关闭定界的大体在接收时触发上限",
    {"wire_file":"network/bodies/n35-response.bin","wire_bytes":large_path.stat().st_size,
     "wire_sha256":hashlib.sha256(large_path.read_bytes()).hexdigest(),"entity_offset":len(large_header),
     "entity_bytes":len(large_entity),"entity_sha256":hashlib.sha256(large_entity).hexdigest(),
     "write_chunk_bytes":4096,"close_after_writes":True},
    "backend_body_limit","submitted_unknown",controls={"accepted_body_bytes_at_most":1048576,
        "accepted_body_bytes_exact":1048576,"accepted_prefix_sha256":hashlib.sha256(large_entity[:1048576]).hexdigest()})
add("N36","wire中的1e400不能变成无限浮点",response(b'{"id":1e400}'),"backend_nonfinite")
add("N37","wire容器深度超16",response(b"["*17+b"0"+b"]"*17),"backend_json_depth")
add("N38","wire的BOM不静默去掉",response(b"\xef\xbb\xbf"+body),"backend_json")

index = {"schema_version": "lab96.network-inputs.v1", "status": "author_inputs_not_executed", "cases": [],
         "fixed_stub_ids_are_not_model_tokenization": True,
         "no_socket_opened_while_authoring": True,
         "test_deadline_override_scope": "Trusted harness only, never accepted from HTTP/ordinary CLI; record override, do not call400ms a180s test."}
for case in cases:
    path = OUT / (case["case_id"].lower()+".json"); write(path, case); raw=path.read_bytes()
    index["cases"].append({"case_id": case["case_id"], "path": "network/"+path.name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
index["case_count"] = len(cases)
write(ROOT / "fixtures/network-index.json", index)
print(json.dumps({"network_cases_authored": len(cases), "sockets_opened": 0, "cases_executed": 0, "model_calls": 0}))
