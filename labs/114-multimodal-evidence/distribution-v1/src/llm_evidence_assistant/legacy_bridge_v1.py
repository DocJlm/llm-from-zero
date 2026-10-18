"""Use the unchanged installed Lab96 distribution; no checkout lookup."""
from pathlib import Path
from importlib.metadata import distribution
import hashlib
from llm_study_assistant import store as legacy_store,jsonio as legacy_jsonio
from llm_study_assistant.resources import validate,release_manifest
from llm_study_assistant.store import Store
from llm_study_assistant.jsonio import AppError,obj
from llm_study_assistant.runtime import Runtime

EXPECTED={'store.py':'315ea409812f7d47fe00341eec4c948f3f9b78f2de9aa8b13809f4e8124860b7','jsonio.py':'0e5820593b4bb680ad4ec0d17c4aa5550a505039a634f538b4af7a8c53bd96f9'}
dist=distribution('llm-study-assistant')
if dist.version!='0.1.0.dev1':raise RuntimeError('legacy_distribution_version')
for module,name in [(legacy_store,'store.py'),(legacy_jsonio,'jsonio.py')]:
    path=Path(module.__file__).resolve()
    if path!=Path(dist.locate_file('llm_study_assistant/'+name)).resolve() or hashlib.sha256(path.read_bytes()).hexdigest()!=EXPECTED[name]:raise RuntimeError('legacy_distribution_identity: '+name)
LEGACY_RELEASE=release_manifest(required=True)
