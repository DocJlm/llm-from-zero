"""Decode with the two tutorial index rules, then remove only the soundtrack and compare RGB bytes."""
from hashlib import sha256
import io
import json
import platform
from pathlib import Path
import subprocess
import tempfile

import decord
import numpy as np

OUT = Path('.references/self-minicpmo-20261214')
CLIP = Path('.references/datawhalechina/self-llm/models/MiniCPM-o/images/01-11.mp4')


def digest(raw):
    return sha256(raw).hexdigest()


def indices(count, fps):
    step = round(fps)
    if step <= 0:
        raise ValueError('zero step')
    points = list(range(0, count, step))
    if len(points) <= 64:
        return points, points.copy()
    span = len(points)/64
    a = [points[int(i*span + span/2)] for i in range(64)]
    b = [points[i] for i in np.linspace(span/2, len(points)-span/2, 64, dtype=int)]
    return a, b


def decode(buf):
    reader = decord.VideoReader(io.BytesIO(buf), ctx=decord.cpu(0), num_threads=1)
    count, fps = len(reader), reader.get_avg_fps()
    api, site = indices(count, fps)
    assert api == site == list(range(0, 418, 30))
    stamps = reader.get_frame_timestamp(api)[:,0].tolist()
    assert stamps == list(range(14))
    frames = reader.get_batch(api).asnumpy()
    assert frames.shape == (14,1440,1080,3) and frames.dtype == np.uint8
    return dict(frames=count, fps=fps, indices=api, seconds=stamps, shape=list(frames.shape),
                sample_bytes=frames.nbytes, rgb=[digest(memoryview(f)) for f in frames],
                rgb_mean=[round(float(f.mean()),4) for f in frames])


def main():
    buf = CLIP.read_bytes()
    assert digest(buf) == '5c0b57c98f82c82ac2e8e1f0fe52f7eda490353b7ed892a2d2197bf4c14a6dfe'
    original = decode(buf)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/'visual.mp4'
        subprocess.run(['ffmpeg','-v','error','-xerror','-nostdin','-protocol_whitelist','file,pipe',
                        '-i',str(CLIP),'-map','0:v:0','-c:v','copy','-an','-n',str(path)], check=True)
        streams = subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type',
                                           '-of','json',str(path)])
        assert json.loads(streams)['streams'] == [{'codec_type':'video'}]
        silent = decode(path.read_bytes())
    assert original == silent
    try:
        indices(9, 0.5)
    except ValueError as ex:
        assert str(ex) == 'zero step'
    else:
        raise AssertionError('expected unsupported rate')
    tests = {}
    for n in [64,65,90,128]:
        api, site = indices(n*30,30)
        assert len(api) == 64 and api == site
        tests[n] = dict(first=api[0], last=api[-1], omitted=[j for j in range(n) if 30*j not in api])
    assert tests[65]['omitted'] == [32]
    drift = indices(1800, 30000/1001)[0][-1] * 1001/30000 - 59
    assert round(drift, 3) == .059
    report = dict(script=digest(Path(__file__).read_bytes()), python=platform.python_version(),
                  decord=decord.__version__, numpy=np.__version__, clip=digest(buf),
                  original=original, video_only=silent, synthetic_count=tests, half_fps_step=round(.5),
                  synthetic_drift_ms=round(1000*drift))
    OUT.mkdir(exist_ok=True)
    (OUT/'decode.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print(original['sample_bytes'], original['indices'], original['rgb_mean'], tests[65])


if __name__ == '__main__':
    main()
