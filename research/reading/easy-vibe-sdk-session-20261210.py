"""Check the tutorial's session-id access against unmodified, pinned parser modules."""
from hashlib import sha1, sha256
from importlib import import_module
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import tomllib

from easy_vibe_backend_map import INDEX, MANIFEST, ROOT

PASSAGES = import_module('easy-vibe-stage3-controls-20261210')
FILE = Path(__file__)
REV = '8411d8eae17fd9531805be343123692d11f23b56'
FILES = {
    "pyproject.toml": "49fd84f6433d1f46872daf5b657e89b79c07d867",
    "src/claude_agent_sdk/types.py": "c97eab1c26db9fc08720a04699af4f9a70ccd7b0",
    "src/claude_agent_sdk/_internal/message_parser.py": "077d7b743318ce25fc90452ca242cf8d9296da96",
    "src/claude_agent_sdk/_errors.py": "5f3eb9c7082065946cf9378347805f847b51f962"
}


def check_reading():
    notes = [json.loads(s) for s in FILE.with_suffix('.jsonl').read_text('utf8').splitlines()]
    assert len(notes)==len({r['path'] for r in notes})==8
    for r in notes:
        assert r['repository']==MANIFEST['repository'] and r['commit']==MANIFEST['commit']
        assert INDEX[r['path']]['blob_sha']==r['blob_sha'] and INDEX[r['path']]['bytes']==r['bytes']
        for key, positions, checksum in [('path','reviewed_nonempty','selected_sha256'),
                                        ('canonical_path','canonical_selected','canonical_selected_sha256')]:
            lines=PASSAGES.checked_text(r[key])
            assert PASSAGES.selected_digest(lines,r[positions])==r[checksum]
            assert lines[172].strip()=='session_id = message.session_id'
            assert lines[177].strip()=='options=ClaudeAgentOptions(resume=session_id),'
        assert r['status']=='duplicate' and r['observation'] and set(r['observation_lines'])<=set(r['reviewed_nonempty'])
        path, line = r['canonical_reading'].split('#L')
        cn=json.loads((ROOT/path).read_text('utf-8-sig').splitlines()[int(line)-1])
        assert cn['status']=='full_text_read' and cn['path']==r['canonical_path'] and cn['commit']==r['commit']
    return len(notes)


def run_parser(snapshot, work):
    # Assemble the parser and its two local imports under an isolated namespace.
    # Python 3.11+ supplies the typing features these three modules need.
    version = None
    for path, expected in FILES.items():
        data=(snapshot/path).read_bytes()
        actual=sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        assert actual==expected, path
        if path=='pyproject.toml':
            version=tomllib.loads(data.decode())['project']['version']
        else:
            target=work/'review_sdk'/Path(path).relative_to('src/claude_agent_sdk')
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
    sys.path.insert(0,str(work))
    try:
        parser=import_module('review_sdk._internal.message_parser')
        types=import_module('review_sdk.types')
        errors=import_module('review_sdk._errors')
        init_frame=dict(type='system',subtype='init',session_id='session-example')
        final_frame=dict(type='result',subtype='success',duration_ms=1,duration_api_ms=0,
                         is_error=False,num_turns=1,session_id='session-example',result='fixture')
        init=parser.parse_message(init_frame)
        assert type(init) is types.SystemMessage and init.subtype=='init'
        try:
            init.session_id
        except AttributeError:
            direct='AttributeError'
        else:
            raise AssertionError('unexpected top-level init field')
        saved=init.data['session_id']
        options=types.ClaudeAgentOptions(resume=saved)
        final=parser.parse_message(final_frame)
        assert type(final) is types.ResultMessage and options.resume==final.session_id==saved
        failed=parser.parse_message(dict(final_frame,subtype='error_during_execution',is_error=True,result=None))
        assert failed.is_error and failed.session_id==saved and failed.result is None
        incomplete=parser.parse_message(dict(type='system',subtype='init'))
        assert 'session_id' not in incomplete.data
        missing={k:v for k,v in final_frame.items() if k!='session_id'}
        try:
            parser.parse_message(missing)
        except errors.MessageParseError as exc:
            assert 'session_id' in str(exc)
            missing_result=type(exc).__name__
        else:
            raise AssertionError('result accepted without session ID')
        return dict(version=version,init_type=type(init).__name__,direct_attribute=direct,nested_id=saved,
                    resume_option=options.resume,final_type=type(final).__name__,result_id=final.session_id,
                    error_result=dict(is_error=failed.is_error,session_id=failed.session_id,result=failed.result),
                    missing_init_id='absent in data',missing_result_id=missing_result)
    finally:
        sys.path.pop(0)


if __name__=='__main__':
    assert __debug__
    with TemporaryDirectory() as temp:
        observed=run_parser(ROOT/'.references/agent-sdk-parser-8411d8ea',Path(temp))
    report=dict(source_commit=REV,git_blobs=FILES,notes=check_reading(),notes_sha256=sha256(FILE.with_suffix('.jsonl').read_bytes()).hexdigest(),
                observed=observed,scope='固定版消息解析器、数据类型和恢复参数对象，输入为自编消息。SDK 网络会话、工具调用、模型生成及实际重连均在本次范围以外。')
    out=FILE.with_suffix('.json')
    if sys.argv[1:]==['--write']:
        out.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        assert not sys.argv[1:] and json.loads(out.read_bytes())==report
    print(report['notes'],report['observed'])
