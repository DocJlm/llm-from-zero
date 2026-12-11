"""Check the V3.2 template against its basic fixture and track synthetic markers across turns."""
from copy import deepcopy
from hashlib import sha1, sha256
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".references/dsa-history-20261211/DeepSeek-V3.2/encoding"


def inputs():
    manifest = json.loads((ROOT / "research/manifests/dsa-messages-20261211.json").read_bytes())
    CACHE.mkdir(exist_ok=True, parents=True)
    data = {}
    for row in manifest["files"]:
        path = CACHE / row["name"]
        if path.exists():
            raw = path.read_bytes()
        else:
            with urlopen(row["url"], timeout=45) as response:
                raw = response.read(row["bytes"] + 1)
        assert len(raw) == row["bytes"] and sha256(raw).hexdigest() == row["sha256"]
        assert sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["blob"]
        if not path.exists():
            path.write_bytes(raw)
        data[row["name"]] = raw
    return data


def baseline(data, encode, parse):
    sample = json.loads(data["test_input.json"])
    messages = sample["messages"]
    messages[0]["tools"] = sample["tools"]
    prompt = encode(messages)
    assert prompt == data["test_output.txt"].decode().strip()
    for idx, empty_field in [(4, "content"), (7, "tool_calls")]:
        expected = deepcopy(messages[idx])
        for call in expected.get("tool_calls", []):
            call.pop("id")
        rendered = encode([messages[idx]], context=messages[:idx])
        decoded = parse(rendered, thinking_mode="thinking")
        assert not decoded.pop(empty_field)
        assert decoded == expected
    return dict(count=len(messages), prompt_sha256=sha256(prompt.encode()).hexdigest(),
                matches_stripped_fixture=True, parsed_indices=[4, 7])


def boundary(encode):
    history = [dict(role="user", content="查阅两册书的库存")]
    for ordinal in (1, 2):
        call = dict(name=f"stock_{ordinal}", arguments=json.dumps(dict(volume=ordinal)))
        history.append(dict(role="assistant", content="", reasoning_content=f"MARK_{ordinal}",
                            tool_calls=[dict(type="function", id=str(ordinal), function=call)]))
        history.append(dict(role="tool", tool_call_id=str(ordinal), content=f"STOCK_{ordinal}"))
    history.append(dict(role="assistant", content="END_FIRST", reasoning_content="MARK_3"))
    history.append(dict(role="user", content="换个问题"))
    original = deepcopy(history)
    turns = []
    for length, markers in [(3, [1]), (5, [1, 2]), (6, [1, 2, 3]), (7, [])]:
        prompt = encode(history[:length])
        kept = [i for i in (1, 2, 3) if f"MARK_{i}" in prompt]
        calls = [i for i in (1, 2) if f"stock_{i}" in prompt]
        results = [i for i in (1, 2) if f"STOCK_{i}" in prompt]
        assert kept == markers
        assert calls == results == ([1] if length == 3 else [1, 2])
        assert ("END_FIRST" in prompt) == (length >= 6)
        turns.append(dict(messages=length, markers=kept, calls=calls, results=results))
    disguised = encode(history[:2] + [dict(role="user", content="STOCK_1")])
    assert "MARK_1" not in disguised and "STOCK_1" in disguised and "stock_1" in disguised
    assert history == original
    return dict(turns=turns, result_as_user_retains_marker=False, original_messages_preserved=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    data = inputs()
    scope = {}
    exec(compile(data["encoding_dsv32.py"], "pinned V3.2 encoder", "exec"), scope)
    def encode(messages, context=None):
        return scope["encode_messages"](messages, thinking_mode="thinking", context=context,
                                        drop_thinking=True, add_default_bos_token=True)
    result = dict(basic=baseline(data, encode, scope["parse_message_from_completion_text"]),
                  synthetic=boundary(encode))
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(result)
