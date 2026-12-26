"""Run the Lab114 locked CPU adapter on independent candidates. No text prompt or speech alignment."""
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LAB=ROOT/'labs/114-multimodal-evidence'
sys.path.insert(0,str(LAB))
import whisper_adapter_v1 as engine


def main(base,folders):
    assert not base.is_relative_to(ROOT)
    assert Path(engine.__file__).resolve()==LAB/'whisper_adapter_v1.py'
    model=engine.WhisperAdapter(ROOT/'.references/multimodal-audio/whisper/code',dict(engine.DEFAULTS))
    weight=ROOT/'.references/part16-audio/tiny.pt'
    for label in folders:
        path=(base/label).resolve(strict=True)
        assert path.parent==base and not (path/'asr').exists()
        report=json.loads((path/'generation.json').read_bytes())
        folder=path/'asr'
        folder.mkdir()
        for item in report['results']:
            assert item['name'] in ('speech-main.wav','speech-correction.wav')
            raw=(path/item['name']).read_bytes()
            assert sha256(raw).hexdigest()==item['sha256']
            signal,artifacts,front=model.preprocess(raw)
            assert front['samples']==item['samples']
            output,receipt=model.transcribe(signal,weight)
            assert receipt['decode_options']['initial_prompt'] is None
            prefix=folder/item['id']
            prefix.with_suffix('.json').write_bytes(output)
            proof=dict(adapter=sha256(Path(engine.__file__).read_bytes()).hexdigest(),
                       invocation=sha256(Path(__file__).read_bytes()).hexdigest(),
                       input_sha256=item['sha256'],output_sha256=sha256(output).hexdigest(),
                       frontend=front,asr=receipt)
            prefix.with_suffix('.receipt').write_bytes((json.dumps(proof,ensure_ascii=False,indent=2)+'\n').encode())
            print(label,item['id'],json.loads(output)['text'],flush=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)<3:
        raise SystemExit('Supply private directory and generated subdirectory names')
    main(Path(sys.argv[1]).resolve(strict=True),sys.argv[2:])
