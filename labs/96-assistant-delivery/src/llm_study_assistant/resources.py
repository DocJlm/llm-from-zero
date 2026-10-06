"""Package-local data and context-specific validators; no repository lookup."""

import json
from functools import lru_cache
from importlib.resources import files

from jsonschema import Draft202012Validator

from .jsonio import AppError, canonical, digest, loads, require, sha


def resource_bytes(name):
    try:
        return files("llm_study_assistant").joinpath(name).read_bytes()
    except (FileNotFoundError, OSError) as exc:
        raise AppError("package_resource_missing", name) from exc


@lru_cache(maxsize=1)
def schema():
    result = json.loads(resource_bytes("schemas/app.schema.json"))
    Draft202012Validator.check_schema(result)
    return result


@lru_cache(maxsize=64)
def validator(name):
    require(name in schema()["$defs"], "unknown_schema")
    return Draft202012Validator({"$schema": schema()["$schema"],
                                "$defs": schema()["$defs"],
                                "$ref": "#/$defs/" + name})


def validate(value, name, code="request_schema"):
    # The caller chooses the type. Never route validation from an untrusted kind.
    error = next(validator(name).iter_errors(value), None)
    if error is not None:
        path = "/".join(str(v) for v in error.absolute_path)
        raise AppError(code, (name + ": " + path + " (" + str(error.validator) + ")")[:512])
    return value


def data(name, type_name):
    value = loads(resource_bytes("data/" + name + ".json"), cap=2097152)
    return validate(value, type_name, "package_data_schema")


def runtime_extensions():
    from .transport_protocol import extension_limits
    extension_schema = json.loads(resource_bytes("schemas/runtime-extension.schema.json"))
    Draft202012Validator.check_schema(extension_schema)
    value = loads(resource_bytes("data/runtime-extension-limits.json"), cap=2048)
    require(Draft202012Validator(extension_schema).is_valid(value), "package_data_schema")
    return extension_limits()


def source_manifest():
    """Actual development bytes, explicitly not an accepted release manifest."""
    root = files("llm_study_assistant")
    entries = []

    def visit(folder, prefix=""):
        for member in sorted(folder.iterdir(), key=lambda v: v.name):
            if member.name == "__pycache__":
                continue
            relative = prefix + member.name
            if member.is_dir():
                visit(member, relative + "/")
            elif member.name != "package-manifest.json":
                raw = member.read_bytes()
                entries.append(dict(path=relative, bytes=len(raw), sha256=sha(raw)))

    visit(root)
    # All required schemas/data must exist even in the development checkout.
    required = ["schemas/" + n + ".json" for n in
                ("app.schema", "vllm-wire.schema", "vllm-profile.schema")]
    required += ["data/" + n + ".json" for n in
                 ("course-pack", "default-policy", "default-config", "retrieval-config",
                  "limits", "prompt-template", "replay-fixtures", "vllm-profile.example")]
    required += ["schemas/runtime-extension.schema.json", "data/runtime-extension-limits.json"]
    present = {e["path"] for e in entries}
    require(all(p in present for p in required), "package_resource_missing")
    manifest = dict(kind="development_source_snapshot", files=entries,
                    release_accepted=False)
    return manifest, digest(manifest)
