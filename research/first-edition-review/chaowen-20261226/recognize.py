"""Second local recognizer. Use only decoded PCM, never feed the speech scripts as ASR context."""
from hashlib import sha256
from pathlib import Path
from io import BytesIO
import json
import sys
import wave

import numpy as np
import sherpa_onnx

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
L114=ROOT/'labs/114-multimodal-evidence/material-b-v1'
MODEL='csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17'
REVISION='2365baeacb507f821a0c8120fcee3d484dba7a07'
FILES={
    'model.int8.onnx':'c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51',
    'tokens.txt':'f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc',
    'sherpa_onnx-2.0.4-cp313-cp313-win_amd64.whl':'b2ebde323122c5fc999fc12c86c928366345821b919055b6b46e5d172fea17c8',
    'sherpa_onnx_core-2.0.4-py3-none-win_amd64.whl':'c4ae7a06bedc35b52f1278c2dbddd5d33758ae0573a11357bcf87577c8502574',
}


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def run(base,labels):
    refs=base/'recognizer'
    assert Path(sherpa_onnx.__file__).resolve().is_relative_to(refs/'site')
    assert sherpa_onnx.__version__=='2.0.4' and not base.is_relative_to(ROOT)
    assert all(sha(refs/key)==want for key,want in FILES.items())
    params=dict(sample_rate=16000,language='zh',num_threads=1,use_itn=False,provider='cpu',
                decoding_method='greedy_search')
    decoder=sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=str(refs/'model.int8.onnx'),tokens=str(refs/'tokens.txt'),**params)
    for label in labels:
        folder=(base/label).resolve()
        assert folder.parent==base and not (folder/'sense.json').exists()
        if label=='original':
            folder.mkdir()
            paths=[(ROOT/item['path'],item['sha256']) for item in json.loads((L114/'material-review-v2.json').read_bytes())['files']]
        else:
            paths=[(folder/item['name'],item['sha256']) for item in json.loads((folder/'generation.json').read_bytes())['results']]
        assert {path.name for path,_ in paths}=={'speech-main.wav','speech-correction.wav'}
        output=dict(source=MODEL,revision=REVISION,assets=FILES,params=params,program=sha(Path(__file__)),results=[])
        for path,expected in paths:
            raw=path.read_bytes()
            assert sha256(raw).hexdigest()==expected
            with wave.open(BytesIO(raw),'rb') as reader:
                assert reader.getparams()[:3]==(1,2,16000)
                pcm=reader.readframes(reader.getnframes())
                assert len(pcm)==reader.getnframes()*2
            signal=np.frombuffer(pcm,dtype='<i2').astype(np.float32)/32768.0
            stream=decoder.create_stream()
            stream.accept_waveform(16000,signal)
            decoder.decode_stream(stream)
            result=stream.result
            output['results'].append(dict(clip=path.name,sha256=expected,text=result.text))
            print(label,path.stem,result.text,flush=True)
        with (folder/'sense.json').open('xb') as f:
            f.write((json.dumps(output,ensure_ascii=False,indent=2)+'\n').encode())


if __name__=='__main__':
    if not __debug__ or len(sys.argv)<3:
        raise SystemExit('Specify private folder and clip sets')
    run(Path(sys.argv[1]).resolve(strict=True),sys.argv[2:])
