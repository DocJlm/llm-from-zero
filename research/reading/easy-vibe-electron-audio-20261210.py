"""Compare a byte copy, then the real pinned nodejs-whisper input conversion on a generated tone."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

FILE = Path(__file__)
ROOT = FILE.resolve().parents[2]
FIXTURE = """
const [utils, audio, namedWav, namedWebm, pcm] = process.argv.slice(1)
const {convertToWavType} = require(utils)
const {readWav} = require(audio)
const quiet = {debug(){}, log(){}, warn(){}, error(){}}
async function run() {
  let directRead
  try { readWav(namedWav); directRead = 'accepted' }
  catch (error) { directRead = error.message }
  const same = await convertToWavType(namedWav, quiet)
  const other = await convertToWavType(namedWebm, quiet)
  const clean = await convertToWavType(pcm, quiet)
  console.log(JSON.stringify({directRead, replaced:same === namedWav, separate:other !== namedWebm,
    passedThrough:clean === pcm, samples:[same,other,clean].map(f => readWav(f).length)}))
}
run().catch(error => { console.error(error.message); process.exitCode=1 })
"""


def media(path):
    values = subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_entries',
                                      'format=format_name:stream=codec_name,sample_rate,channels',
                                      '-of','json',str(path)])
    data = json.loads(values)
    stream, = data['streams']
    return dict(container=data['format']['format_name'], codec=stream['codec_name'],
                hz=int(stream['sample_rate']), channels=stream['channels'])


def run():
    manifest = json.loads((ROOT/'research/manifests/nodejs-whisper-20261210.json').read_bytes())
    source = ROOT/manifest['cache']
    for row in manifest['files']:
        raw = (source/row['path']).read_bytes()
        assert sha256(raw).hexdigest()==row['sha256'] and len(raw)==row['bytes']
    with TemporaryDirectory() as directory:
        work = Path(directory)
        pcm, encoded = work/'source.wav', work/'recording.webm'
        disguised = work/'byte-copy.wav'
        payload = b''.join(struct.pack('<h',6000 if i % 40 < 20 else -6000) for i in range(16000))
        with wave.open(str(pcm),'wb') as wavefile:
            wavefile.setparams((1,2,16000,0,'NONE','not compressed'))
            wavefile.writeframes(payload)
        pcm_before = pcm.read_bytes()
        subprocess.run(['ffmpeg','-v','error','-i',str(pcm),'-c:a','libopus','-b:a','48k',
                        '-fflags','+bitexact','-flags:a','+bitexact',str(encoded)],check=True)
        shutil.copyfile(encoded,disguised)
        original = encoded.read_bytes()
        assert original==disguised.read_bytes()
        before = media(disguised)
        esbuild = ROOT/'node_modules/@esbuild/win32-x64/esbuild.exe' if sys.platform=='win32' else ROOT/'node_modules/.bin/esbuild'
        subprocess.run([str(esbuild),str(source/'src/utils.ts'),str(source/'src/audio.ts'),'--bundle',
                        '--platform=node','--format=cjs','--out-extension:.js=.cjs','--outdir='+str(work),
                        '--log-level=error'],check=True)
        raw = subprocess.check_output(['node','-e',FIXTURE,str(work/'utils.cjs'),str(work/'audio.cjs'),
                                      str(disguised),str(encoded),str(pcm)])
        receipt = json.loads(raw)
        assert receipt == dict(directRead='Expected a RIFF/WAVE audio file',replaced=True,separate=True,
                               passedThrough=True,samples=[16000,16000,16000])
        normal = encoded.with_suffix('.wav')
        after = media(disguised)
        assert before==dict(container='matroska,webm',codec='opus',hz=48000,channels=1)
        assert after==media(normal)==dict(container='wav',codec='pcm_s16le',hz=16000,channels=1)
        assert pcm.read_bytes()==pcm_before and encoded.read_bytes()==original
        with wave.open(str(disguised)) as wav1, wave.open(str(normal)) as wav2:
            decoded = wav1.readframes(wav1.getnframes())
            assert len(decoded)==32000 and decoded==wav2.readframes(wav2.getnframes())
        assert not list(work.glob('*.temp.wav'))
    return dict(revision=manifest['revision'],seconds=1,before=before,after=after,wrapper=receipt,
                source_pcm_sha256=sha256(payload).hexdigest(),decoded_pcm_sha256=sha256(decoded).hexdigest(),
                ffmpeg=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0],
                node=subprocess.check_output(['node','--version'],text=True).strip(),
                scope='合成单声道方波；运行固定包装库的转换和 WAV 读取函数。未启用麦克风或识别引擎。')


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([], ['--write'])
    result=run()
    output=FILE.with_suffix('.json')
    if sys.argv[1:]:
        output.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        earlier=json.loads(output.read_bytes())
        assert all(result[k]==earlier[k] for k in ('revision','seconds','before','after','wrapper','source_pcm_sha256'))
        if result['ffmpeg']==earlier['ffmpeg']:
            assert result['decoded_pcm_sha256']==earlier['decoded_pcm_sha256']
    print(result['before'],result['after'],result['wrapper'])
