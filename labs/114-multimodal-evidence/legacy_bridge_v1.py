"""Use the unchanged Lab96 local store; this source bridge is not an installed release."""
from pathlib import Path
import hashlib,sys

LEGACY=Path(__file__).resolve().parents[1]/'96-assistant-delivery/src'
EXPECTED={'store.py':'315ea409812f7d47fe00341eec4c948f3f9b78f2de9aa8b13809f4e8124860b7',
          'jsonio.py':'0e5820593b4bb680ad4ec0d17c4aa5550a505039a634f538b4af7a8c53bd96f9'}
for name,digest in EXPECTED.items():
    if hashlib.sha256((LEGACY/'llm_study_assistant'/name).read_bytes()).hexdigest()!=digest:
        raise RuntimeError('legacy_source_changed: '+name)
sys.path.insert(0,str(LEGACY))
from llm_study_assistant import store as legacy_store,jsonio as legacy_jsonio
for module,name in [(legacy_store,'store.py'),(legacy_jsonio,'jsonio.py')]:
    if Path(module.__file__).resolve()!=(LEGACY/'llm_study_assistant'/name).resolve():raise RuntimeError('legacy_module_shadowed')
from llm_study_assistant.store import Store
from llm_study_assistant.jsonio import AppError,obj
from llm_study_assistant.resources import validate
from llm_study_assistant.runtime import Runtime
