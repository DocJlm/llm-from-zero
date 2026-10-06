"""Package-local data and context-specific validators; no repository lookup."""

import json
import re
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, distribution
from importlib.resources import files

from jsonschema import Draft202012Validator

from .jsonio import AppError, canonical, digest, loads, require, sha


RUNTIME_MODULES = ('__init__', '__main__', 'checking', 'cli', 'jsonio', 'network', 'network_worker',
                   'resources', 'retrieval', 'runtime', 'scheduler', 'server', 'store', 'transport_protocol', 'vllm')
REQUIRED_DATA = ('course-pack', 'default-policy', 'default-config', 'retrieval-config', 'limits',
                 'prompt-template', 'replay-fixtures', 'vllm-profile.example', 'runtime-extension-limits')
REQUIRED_SCHEMAS = ('app.schema', 'vllm-wire.schema', 'vllm-profile.schema', 'runtime-extension.schema')


def package_entries():
    entries = []

    def visit(folder, prefix=''):
        for member in sorted(folder.iterdir(), key=lambda v: v.name):
            if member.name == '__pycache__':
                continue
            relative = prefix + member.name
            if member.is_dir():
                visit(member, relative + '/')
            elif member.name != 'package-manifest.json':
                raw = member.read_bytes()
                entries.append(dict(path=relative, bytes=len(raw), sha256=sha(raw)))

    visit(files('llm_study_assistant'))
    return entries


def release_manifest(*, required=False):
    """Check a distribution locally, without loading its possibly missing schema."""
    root = files('llm_study_assistant')
    if not root.joinpath('package-manifest.json').is_file():
        try:
            distribution('llm-study-assistant')
        except PackageNotFoundError:
            require(not required, 'release_not_built')
            return None
        raise AppError('package_integrity', 'package-manifest.json')
    try:
        raw = resource_bytes('package-manifest.json')
        value = loads(raw, cap=524288)
        # Attempt metadata uses the canonical object digest. Distribution bytes
        # use that same encoding, so file and persisted identities cannot diverge.
        require(raw == canonical(value), 'package_integrity', 'manifest encoding')
        from . import __version__
        require(isinstance(value, dict) and set(value) == {'schema_version', 'kind', 'package_version', 'files'}, 'package_integrity')
        require(value['schema_version'] == 'lab96.package.v1' and value['kind'] == 'package_manifest'
                and value['package_version'] == __version__, 'package_integrity')
        require(isinstance(value['files'], list) and 1 <= len(value['files']) <= 512, 'package_integrity')
        names = set()
        for entry in value['files']:
            require(isinstance(entry, dict) and set(entry) == {'path', 'bytes', 'sha256'}, 'package_integrity')
            name = entry['path']
            require(isinstance(name, str) and re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*', name)
                    and not any(p in ('.', '..', '__pycache__') for p in name.split('/'))
                    and name != 'package-manifest.json' and name not in names, 'package_integrity')
            names.add(name)
            require(type(entry['bytes']) is int and entry['bytes'] >= 0 and isinstance(entry['sha256'], str)
                    and re.fullmatch('[a-f0-9]{64}', entry['sha256']), 'package_integrity')
            body = resource_bytes(name)
            require(len(body) == entry['bytes'] and sha(body) == entry['sha256'], 'package_integrity', name)
        necessary = {name + '.py' for name in RUNTIME_MODULES}
        necessary |= {'schemas/' + name + '.json' for name in REQUIRED_SCHEMAS}
        necessary |= {'data/' + name + '.json' for name in REQUIRED_DATA}
        necessary |= {'web/index.html', 'web-assets-manifest.json', 'licenses/LICENSE.md',
                      'licenses/NOTICE.md', 'licenses/Vue-MIT.txt', 'licenses/license-sources.json'}
        require(necessary <= names, 'package_integrity', 'required members')
        actual = {e['path']: e for e in package_entries()}
        require(set(actual) == names and all(actual[e['path']] == e for e in value['files']), 'package_integrity')
        return value, sha(raw)
    except (AppError, OSError, TypeError, KeyError, ValueError) as exc:
        raise AppError('package_integrity', '包内文件缺失或身份不符；请重新安装完整发行包。') from exc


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
    release = release_manifest()
    if release is not None:
        return release
    entries = package_entries()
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
