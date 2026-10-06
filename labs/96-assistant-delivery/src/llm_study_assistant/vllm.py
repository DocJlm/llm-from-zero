"""Finite vLLM wire adapter; declarations are not server/model attestations."""

import json
from functools import lru_cache

from jsonschema import Draft202012Validator

from .jsonio import AppError, loads, require
from .resources import resource_bytes


@lru_cache(maxsize=5)
def wire_validator(name):
    schema = json.loads(resource_bytes("schemas/vllm-wire.schema.json"))
    require(name in schema["$defs"], "unknown_schema")
    return Draft202012Validator({"$schema": schema["$schema"], "$defs": schema["$defs"], "$ref": "#/$defs/" + name})


def validate_wire(value, name, code="backend_schema"):
    require(wire_validator(name).is_valid(value), code)
    return value


def request(role, profile, packet):
    value = dict(model=profile["served_model"], messages=packet["messages"], add_generation_prompt=True,
                 continue_final_message=False, add_special_tokens=False, chat_template_kwargs=dict(enable_thinking=False))
    if role == "tokenize":
        value.update(return_token_strs=False)
    else:
        value.update(max_completion_tokens=512, n=1, stream=False, temperature=0, top_p=1, top_k=-1,
                     min_p=0, seed=0, return_token_ids=True)
    return validate_wire(value, "TokenizeRequest" if role == "tokenize" else "ChatRequest", "backend_contract")


def parse_wire(raw, *, tokenize=False):
    try:
        return loads(raw, cap=1048576)
    except AppError as exc:
        code = {"invalid_utf8": "backend_utf8", "duplicate_json_key": "backend_duplicate_key",
                "nonfinite_json": "backend_nonfinite", "json_depth": "backend_json_depth"}.get(exc.code, "backend_json")
        raise AppError("tokenize_contract" if tokenize else code) from exc


def token_precheck(raw, artifact_id):
    value = parse_wire(raw, tokenize=True)
    validate_wire(value, "TokenizeResponse", "tokenize_contract")
    require(value["count"] == len(value["tokens"]), "tokenize_contract")
    window = min(8192, value["max_model_len"])
    return dict(artifact_id=artifact_id, count=value["count"], token_ids=value["tokens"],
                server_max_model_len=value["max_model_len"], effective_window=window,
                output_reserve=512, passed=value["count"] + 512 <= window)


def candidate(raw, profile, precheck):
    value = parse_wire(raw)
    require(not (isinstance(value, dict) and "error" in value), "backend_error")
    validate_wire(value, "ChatResponse")
    choice = value["choices"][0]
    usage = value["usage"]
    require(value["model"] == profile["served_model"] and value["prompt_token_ids"] == precheck["token_ids"] and
            usage["prompt_tokens"] == len(value["prompt_token_ids"]) and
            usage["completion_tokens"] == len(choice["token_ids"]) and
            usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"] and
            usage["total_tokens"] <= precheck["effective_window"], "backend_contract")
    message = choice["message"]
    require(message.get("refusal") in (None, ""), "backend_refusal")
    require(message.get("reasoning") in (None, ""), "backend_reasoning")
    require(choice["finish_reason"] != "length", "backend_length")
    require(choice["finish_reason"] == "stop", "backend_finish_reason")
    require(isinstance(message["content"], str), "backend_contract")
    # Preserve the exact decoded content, including whitespace. No fences,
    # prose or truncated JSON are repaired, stripped or reserialized here.
    return message["content"].encode("utf-8")
