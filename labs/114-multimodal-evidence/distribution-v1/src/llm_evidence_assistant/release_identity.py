"""Local integrity checks, not a signature or an adversarial trust boundary."""
from pathlib import Path
from importlib.metadata import distribution,version
import hashlib,json,re

def verify(expected):
    root=Path(__file__).resolve().parent
    dist=distribution('llm-evidence-assistant')
    if dist.version!=expected or Path(dist.locate_file('llm_evidence_assistant/__init__.py')).resolve()!=root/'__init__.py':
        raise RuntimeError('evidence_distribution_identity')
    raw=(root/'package-manifest.json').read_bytes();value=json.loads(raw)
    if value.get('schema')!='lab114.package.v1' or value.get('version')!=expected:raise RuntimeError('evidence_manifest_identity')
    declared={}
    for item in value['files']:
        name=item['path']
        if not re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*',name) or any(p in ('.','..','__pycache__') for p in name.split('/')) or name in declared:raise RuntimeError('evidence_manifest_path')
        body=(root/name).read_bytes()
        if len(body)!=item['bytes'] or hashlib.sha256(body).hexdigest()!=item['sha256']:raise RuntimeError('evidence_package_integrity: '+name)
        declared[name]=item
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='package-manifest.json'}
    if actual!=set(declared):raise RuntimeError('evidence_package_members')
    for name,pin in [('Pillow','12.3.0'),('jsonschema','4.26.0')]:
        if version(name)!=pin:raise RuntimeError('evidence_dependency_version: '+name)
    return {'version':expected,'manifest_sha256':hashlib.sha256(raw).hexdigest(),'members':len(declared),'package_root':str(root)}
