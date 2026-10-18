"""Installed entry points. Commands delegate to the source-bound implementations."""
import importlib,json,sys
from importlib.metadata import version
from . import RELEASE

COMMANDS={'serve':'web_cli_v1','workspace':'workspace_cli_v3','model':'model_cli_v3','asr':'asr_cli_v1','import':'import_bundle_v1','resolve':'resolve_v1'}
def main():
    if len(sys.argv)<2 or sys.argv[1] in ('-h','--help'):
        print('llm-evidence {doctor,serve,workspace,model,asr,import,resolve} [arguments]');return 0
    command=sys.argv[1]
    if command=='doctor':
        if len(sys.argv)!=2:raise SystemExit('doctor takes no arguments')
        from .legacy_bridge_v1 import LEGACY_RELEASE
        from .web_service_v1 import load_assets
        print(json.dumps({'release':RELEASE,'legacy_manifest_sha256':LEGACY_RELEASE[1],'web_assets':len(load_assets()),'dependencies':{n:version(n) for n in ('llm-study-assistant','Pillow','jsonschema')},'model_loaded':False},ensure_ascii=False));return 0
    if command not in COMMANDS:raise SystemExit('Unknown command: '+command)
    sys.argv=[sys.argv[0],*sys.argv[2:]]
    return importlib.import_module('.'+COMMANDS[command],__package__).main()
