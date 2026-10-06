"""Interactive acceptance driver copied outside the repository before running.

Imports the installed package only. Loopback peer responses are authored N01
bytes, never a model/tokenizer measurement. Capabilities remain in memory.
"""
import argparse
import base64
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
import traceback

import llm_study_assistant
from llm_study_assistant.jsonio import loads, obj, sha
from llm_study_assistant.resources import data
from llm_study_assistant.runtime import Runtime
from llm_study_assistant.server import HTTPService
from llm_study_assistant.vllm import validate_wire


class AuthoredPeer:
    def __init__(self, fixture):
        self.fixture = fixture
        self.socket = socket.socket(); self.socket.bind(('127.0.0.1',0)); self.socket.listen(4); self.socket.settimeout(.1)
        self.port = self.socket.getsockname()[1]
        self.stop = threading.Event(); self.holding = threading.Event()
        self.mode = 'complete'; self.requests = []; self.errors = []; self.app = None
        self.thread = threading.Thread(target=self.work, name='authored-vllm-peer'); self.thread.start()

    def work(self):
        try:
            while not self.stop.is_set():
                try: conn, _ = self.socket.accept()
                except socket.timeout: continue
                except OSError:
                    if self.stop.is_set(): break
                    raise
                with conn:
                    conn.settimeout(3); raw = b''
                    while b'\r\n\r\n' not in raw:
                        part=conn.recv(4096); assert part; raw+=part; assert len(raw)<=65536
                    headers, body = raw.split(b'\r\n\r\n',1)
                    lines=headers.decode('iso-8859-1').split('\r\n'); method,path,_=lines[0].split(' ')
                    lengths=[v.split(':',1)[1].strip() for v in lines[1:] if v.lower().startswith('content-length:')]
                    assert len(lengths)==1; length=int(lengths[0]); assert length<=65536
                    while len(body)<length:
                        part=conn.recv(length-len(body)); assert part; body+=part
                    assert len(body)==length and method=='POST'
                    assert not any(v.lower().startswith('authorization:') for v in lines[1:])
                    role='tokenize' if path=='/tokenize' else 'generate'; assert path in ('/tokenize','/v1/chat/completions')
                    value=loads(body); validate_wire(value,'TokenizeRequest' if role=='tokenize' else 'ChatRequest')
                    with self.app.store.snapshot() as con:
                        active=[a for a in self.app.store.all(con,'attempts') if a['status']=='running']; assert len(active)==1
                        packet=self.app.store.get(con,'packets',active[0]['packet_id']); assert value['messages']==packet['messages']
                    record=dict(role=role,path=path,attempt_id=active[0]['attempt_id'],body_sha256=sha(body),
                        body_base64=base64.b64encode(body).decode(),received_monotonic_ns=time.monotonic_ns(),authored_response=True)
                    self.requests.append(record)
                    if role=='generate' and self.mode=='slow_body':
                        response=next(e for e in self.fixture['exchanges'] if e['role']=='generate')['response']['wire']
                        wire=base64.b64decode(response['base64']); assert sha(wire)==response['sha256']
                        header,entity=wire.split(b'\r\n\r\n',1)
                        record.update(authored_slow_body=True,delay_per_byte_ms=200,body_bytes_sent=0,response_wire_sha256=sha(wire))
                        conn.sendall(header+b'\r\n\r\n'); self.holding.set()
                        try:
                            for byte in entity:
                                if self.stop.is_set(): break
                                conn.sendall(bytes([byte])); record['body_bytes_sent']+=1
                                self.stop.wait(.2)
                        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):
                            record['client_connection_closed']=True
                        finally: self.holding.clear()
                    elif role=='generate' and self.mode=='hold':
                        record['held_without_response']=True; self.holding.set()
                        # Explicit test peer wait, longer than normal browser operations.
                        # A client cancellation does not assert the remote calculation ended.
                        self.stop.wait(90)
                        self.holding.clear()
                    else:
                        response=next(e for e in self.fixture['exchanges'] if e['role']==role)['response']['wire']
                        wire=base64.b64decode(response['base64']); assert len(wire)==response['bytes'] and sha(wire)==response['sha256']
                        conn.sendall(wire); record['response_wire_sha256']=sha(wire)
        except Exception: self.errors.append(traceback.format_exc())

    def close(self):
        self.stop.set(); self.socket.close(); self.thread.join(timeout=3)
        assert not self.thread.is_alive()


def main():
    p=argparse.ArgumentParser()
    for name in ('work','fixture','browser','out'): p.add_argument('--'+name,type=Path,required=True)
    args=p.parse_args(); secrets=[]; sequence=0; app=service=peer=None
    assert Path(llm_study_assistant.__file__).is_relative_to(Path(sys.prefix))
    def emit(record):
        safe=json.dumps(record,ensure_ascii=False)
        for secret in secrets: safe=safe.replace(secret,'[REDACTED]')
        with (args.out/'actions.jsonl').open('a',encoding='utf-8') as f: f.write(safe+'\n')
        print(safe,flush=True)
    def browser(command,sensitive=False):
        nonlocal sequence
        sequence+=1
        options=dict(stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) if command[0]=='open' else dict(capture_output=True)
        try:
            result=subprocess.run([str(args.browser),'--session','lab96-installed',*command],**options,
                text=True,encoding='utf-8',errors='replace',timeout=45,creationflags=subprocess.CREATE_NO_WINDOW)
        except subprocess.TimeoutExpired:
            emit(dict(sequence=sequence,error='browser_driver_timeout',command='sensitive' if sensitive else command)); return
        emit(dict(sequence=sequence,command=['fill','capability','[REDACTED]'] if sensitive else command,
                  exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        return result
    def cli(*command,expected=0):
        result=subprocess.run([sys.executable,'-I','-B','-m','llm_study_assistant',*map(str,command),
            '--workspace',str(args.work),'--json'],capture_output=True,text=True,encoding='utf-8',timeout=30)
        value=json.loads(result.stdout or result.stderr)
        emit(dict(cli=list(map(str,command)),exit_code=result.returncode,response=value))
        assert result.returncode==expected
        return value
    def start(port=0):
        nonlocal app,service
        app=Runtime(args.work,writable=True); service=HTTPService(app,port=port)
        secrets.append(service.capability); service.start()
        if peer: peer.app=app
        emit(dict(started=True,origin=service.origin,package_manifest=app.code_sha,module=llm_study_assistant.__file__,prefix=sys.prefix))
    def checkpoint(label):
        with app.store.snapshot() as con:
            attempts=app.store.all(con,'attempts'); workers=[]
            for artifact in app.store.all(con,'raw_artifacts'):
                record=app.store.get(con,'metadata','network-'+artifact['artifact_id'],required=False)
                if record: workers.append(record)
        values=dict(label=label,attempts=[app.read_attempt(a['attempt_id']) for a in attempts],notes=app.notes(),workers=workers,
                    peer_requests=peer.requests if peer else [],peer_errors=peer.errors if peer else [],peer_holding=peer.holding.is_set() if peer else False)
        safe=json.dumps(values,ensure_ascii=False,indent=2)
        for secret in secrets: assert secret not in safe
        (args.out/(label+'.json')).write_text(safe+'\n',encoding='utf-8')
        emit(dict(checkpoint=label,attempt_ids=[a['attempt_id'] for a in attempts],notes=len(values['notes']['items']),
                  statuses=[a['status'] for a in attempts],worker_records=len(workers),peer_requests=len(values['peer_requests']),peer_holding=values['peer_holding']))
        return values
    def restart(revoke=False):
        nonlocal app,service
        before=checkpoint('before-revoke' if revoke else 'before-restart')
        old_cap=service.capability; port=service.port
        service.close(); assert not service.thread.is_alive() and not service.scheduler.thread.is_alive(); app.close()
        if revoke:
            policy=obj('policy_update',operation_id='installed-ui-revoke',expected_revision=1,allowed_collections=[],denied_documents=[],allow_note_write=True,allow_review=True)
            path=args.work.parent/'policy.json'; path.write_text(json.dumps(policy,ensure_ascii=False),encoding='utf-8')
            cli('policy','update','--input',path)
        for note in before['notes']['items']:
            cli('note','show','--note',note['note_id'])
        start(port)
        conn=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
        conn.request('GET','/api/status',headers={'Authorization':'Bearer '+old_cap}); response=conn.getresponse(); body=json.loads(response.read()); conn.close()
        assert response.status==401 and body['error_code']=='unauthorized'
        emit(dict(old_token_http_status=response.status,restarted_same_port=True,revoked=revoke))
        if revoke:
            for old in before['attempts']:
                aid=old['attempt']['attempt_id']; artifact=old['artifacts'][0]['artifact_id'] if old['artifacts'] else None
                view=app.read_attempt(aid,artifact)
                assert view['visibility']=='redacted' and view['packet'] is None and view['draft'] is None and view['requested_artifact'] is None
            assert all(app.read_note(n['note_id'])['visibility']=='redacted' for n in before['notes']['items'])
            emit(dict(old_attempts_and_raw_redacted=True,old_notes_redacted=True))
        checkpoint('after-revoke' if revoke else 'after-restart')
    try:
        cli('init'); cli('task','create','--task-id','browser-task','--title','CLI 与网页共用的学习任务')
        initial=cli('ask','--task','browser-task','--query','独立网页验收：为什么重算要保留原来的尝试？')
        assert initial['draft']
        emit(dict(CLI_attempt_id=initial['attempt']['attempt_id'],CLI_request_id=initial['attempt']['request_id']))
        start()
        for command in (['open',service.origin+'/'],['wait','--load','networkidle'],['set','viewport','1440','1000'],
                        ['screenshot',str((args.out/'01-installed-connect.png').resolve())],['snapshot','-i'],['errors'],['console']):
            result=browser(command); assert result and result.returncode==0
        for line in sys.stdin:
            request=json.loads(line); action=request.get('action')
            if action=='close': break
            if action=='fill_capability': browser(['fill',request['ref'],service.capability],True)
            elif action=='checkpoint': checkpoint(request['label'])
            elif action=='cancel_when_received':
                assert peer and peer.holding.wait(8), 'owned peer did not receive generation request'
                checkpoint('received-before-UI-cancel')
                label=browser(['eval', "document.querySelector('.run-line button')?.textContent"])
                assert label and json.loads(label.stdout)=='取消这次尝试'
                browser(['focus','.run-line button']); browser(['press','Enter'])
                result=browser(['wait','.status-pill.cancelled']); assert result and result.returncode==0
                checkpoint('UI-cancelled')
            elif action=='restart': restart(request.get('revoke',False))
            elif action=='peer':
                if peer is None:
                    peer=AuthoredPeer(json.loads(args.fixture.read_bytes())); peer.app=app
                    profile=data('vllm-profile.example','GenerationProfile'); profile['port']=peer.port
                    receipt=app.configure_model(obj('model_configure',operation_id='installed-ui-model-config',expected_config_sha256=app.status()['config_sha256'],generation_profile=profile))
                    emit(dict(trusted_authored_peer_configuration=receipt,actual_peer_port=peer.port,real_model=False))
                assert request['mode'] in ('complete','hold','slow_body'); peer.mode=request['mode']
                emit(dict(authored_peer_mode=peer.mode))
            else: browser(request['browser'])
    finally:
        browser(['close'])
        if service:
            service.close()
            final=checkpoint('final')
            assert all(w['worker']['exit_confirmed'] and w['worker']['reader_threads_finished'] for w in final['workers'])
            emit(dict(service_closed=True,http_closed=not service.thread.is_alive(),scheduler_closed=not service.scheduler.thread.is_alive()))
        if peer:
            peer.close(); emit(dict(peer_closed=True,peer_errors=peer.errors)); assert not peer.errors
        if app: app.close()


if __name__=='__main__': main()
