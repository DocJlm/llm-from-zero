"""Run installed SDK transcript and device-buffer code on local synthetic events and PCM."""
import asyncio
from hashlib import sha256
from importlib.metadata import version
import inspect
import json
from pathlib import Path
import struct
from types import SimpleNamespace

from mistralai.client.models import AudioSessionCreateResponse
from mistralai.extra.voice_agents import audio, events, session

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
manifest = json.loads((ROOT/'research/manifests/voxtral3-session-20261114.json').read_bytes())
assert version('mistralai') == '3.7.0'
for module in (audio, events, session):
    filename = 'src--mistralai--extra--voice_agents--'+Path(module.__file__).name
    raw = (ROOT/manifest['snapshot']/filename).read_bytes()
    assert sha256(raw).hexdigest() == manifest['files'][filename]['sha256']
    assert Path(inspect.getfile(module)).read_bytes().replace(b'\r\n', b'\n') == raw.replace(b'\r\n',b'\n')


async def run():
    # No microphone, speakers, remote session, account or LiveKit room. Simulate the device asking for N frames.
    output = audio.DefaultAudioInterface(output_buffer_size_ms=2)
    output._output_stream = SimpleNamespace(is_active=lambda:True)
    output._pyaudio_module = SimpleNamespace(paContinue=0, paComplete=1)
    output._running = True
    response = AudioSessionCreateResponse(id='local-example', participant_token='local-fixture', server_url='wss://example.invalid',
                                          created_at='2026-01-01T00:00:00Z', expires_at='2026-01-01T00:05:00Z')
    deletions = []
    async def record_close(id):
        deletions.append(id)
    voice = session.VoiceAgentSession(response, delete_remote_session=record_close, audio_interface=output)
    snapshots = []
    def snapshot(_):
        snapshots.append([(v.id,v.role,v.content,v.final) for v in voice.transcript])
    voice.on('transcript',snapshot)
    messages = [('a','assistant','deliver the jade parcel',False),('u','user','west gate',True),
                ('a','assistant','deliver the jade',True),('z','assistant','west gate confirmed',True)]
    for ts,(id,role,content,final) in enumerate(messages):
        name,event = events.parse_voice_agent_event(dict(type='transcription.segment',id=id,role=role,
                                                         content=content,final=final,ts=float(ts)))
        await voice._handle_transport_event(name,event)
    assert [len(s) for s in snapshots] == [1,2,2,3]
    assert snapshots[2] == [('a','assistant','deliver the jade',True),('u','user','west gate',True)]
    def pull(frames):
        raw, flag = output._output_callback(None, frames, {}, 0)
        assert flag == 0
        return list(struct.unpack('<'+'h'*frames,raw))
    await voice._handle_transport_event('audio',struct.pack('<3h',11,22,33))
    first = pull(2)
    await voice._handle_transport_event('audio',struct.pack('<h',44))
    second = pull(4)
    assert first == [11,22] and second == [33,44,0,0]
    # At 48 kHz the configured 2 ms bounded buffer retains 96 mono PCM16 samples.
    await voice._handle_transport_event('audio',struct.pack('<100h',*range(1,101)))
    overflow = pull(2)
    assert overflow == [5,6]
    pending = len(output._output_buffer)
    assert pending == 94*2
    await voice.close()
    await voice.close()
    assert not output._output_buffer and len(voice.transcript)==3 and deletions==['local-example']
    return dict(scope='Actual installed 3.7.0 Python methods, constructed response and events, fake device and remote deletion callback. No remote call, acoustic recognition or hearing test.',
                revision=manifest['revision'], snapshots=snapshots, outputs=[first,second], overflow_head=overflow,
                queued_bytes_before_close=pending, queued_bytes_after_close=len(output._output_buffer),
                segment_count_after_close=len(voice.transcript), close_callbacks=len(deletions))


evidence = asyncio.run(run())
(HERE/'session-results.json').write_bytes((json.dumps(evidence,indent=2)+'\n').encode())
print('Checked 4 transcript updates, 3 playback callbacks and double close.')
