"""Read saved A/B evidence and check chapter arithmetic; never rerun media/models."""
from pathlib import Path
from fractions import Fraction as F
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/video-section4-source-math-v1.json'


def identity(path):
    raw = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(raw),
            'sha256': hashlib.sha256(raw).hexdigest()}


def main():
    if OUT.exists():
        raise SystemExit('Preserve the prior receipt; inspect it instead of overwriting.')
    if not __debug__:
        raise SystemExit('Do not disable assertions.')
    a_path = ROOT / 'labs/107-video-time-evidence/results/first-run-v1/results.json'
    b_path = ROOT / 'labs/107-video-time-evidence/results/media-first-v1/report.json'
    assert identity(a_path)['sha256'] == '7cfbd34bf191463ac9f2c4fdb32caf10e6809b39fb88f143133e9cdf922f16d7'
    assert identity(b_path)['sha256'] == 'e01bb211560f195b9c2c340378f6ecfbb32c8797589852dde4b598255b5d458e'
    a = {c['id']: c for c in json.loads(a_path.read_bytes())}
    b = {c['id']: c['observations'] for c in json.loads(b_path.read_bytes())['cases']}
    rows = []

    def check(label, actual, expected, scope):
        passed = actual == expected
        rows.append({'id': label, 'actual': actual, 'expected': expected,
                     'passed': passed, 'scope': scope})
        return passed

    video, audio = b['B04']['metadata']['streams']
    rate = int(audio['sample_rate'])
    lamp_index = b['B04']['lamp_frame_indices'][0]
    lamp = F(b['B04']['video_frames']['frames'][lamp_index]['pts']) * F(video['time_base'])
    sample_index = b['B04']['alignment']['signal_sample_interval'][0]
    onset = F(audio['start_pts']) * F(audio['time_base']) + F(sample_index, rate)
    check('S4-01-shared-onset', [str(lamp), str(onset)], ['28/25', '28/25'], 'Saved B04 PTS/time_base and decoded signal index')
    independent = onset - F(audio['start_time']) - (lamp - F(video['start_time']))
    check('S4-02-independent-zero', [str(independent), b['B05']['alignment']['signal_minus_lamp']], ['1/20', '1/20'], 'Coordinate arithmetic compared with saved B05')
    left, right = F('1.10'), F('1.35')
    n0, n1 = (left-F(audio['start_time']))*rate, (right-F(audio['start_time']))*rate
    check('S4-03-audio-crop', [int(n0), int(n1), int(n1-n0), sample_index-int(n0)], [7200, 19200, 12000, 960], 'Half-open sample interval; boundaries are exactly integral here')
    kept = [i for i,t in enumerate(b['B04']['video_times']) if left <= F(t) < right]
    crop_times = [str(F(b['B04']['video_times'][i])-left) for i in kept]
    check('S4-04-video-crop', [kept, crop_times], [[3,4,5,6,7,8], b['B06']['video_times']], 'PTS inclusion policy, not display-interval overlap')
    last = b['B06']['audio_timing'][-1]
    end = F(last['offset_samples']+last['samples'], rate)
    check('S4-05-audio-extent', [last['offset_samples'],last['samples'],str(end)], [9184,2816,'1/4'], 'Cumulative sample coverage with continuous sample clock')
    check('S4-06-duration-evidence', [b['B06']['video_times'][-1], all(d['duration_seconds'] is None for d in b['B06']['duration_observations']), str(F(b['B06']['format_duration']))], ['11/50',True,'11/50'], 'Keep absent video duration and observed format summary distinct from audio coverage')
    check('S4-07-subtitle-map', [str(F('0.02')+left),str(F('0.15')+left)], ['28/25','5/4'], 'Author-added label only; not ASR or an action boundary')
    args = a['T19']['arguments']; alpha, beta = F(args['scale']), F(args['offset'])
    mapped = [str(alpha*F(t)+beta) for t in args['local_times']]
    residual = alpha*100+beta-(100+beta)
    check('S4-08-affine-clock', [mapped,str(residual)], [a['T19']['result']['common_times'],'1/10'], 'Authored affine clock, not measured device drift')
    original_pts = b['B04']['video_frames']['frames'][kept[0]]['pts']
    check('S4-09-inverse-reference', [kept[0],original_pts,str(F(b['B06']['video_times'][0])+left)], [3,71680,'28/25'], 'B06 image0 maps to B04 CFR frame3, not authored VFR frame label3')
    check('S4-10-seek-is-not-filter', [b['B07']['actual_interval_times'],b['B07']['precise_times'],b['B07']['interval_equals_precise']], [['0'],['1/5','6/25'],False], 'Existing first probe output; no seek rerun')
    check('TS-01-paper-score-count', [196*8+1,196+8+2,str(F(196*8+1,196+8+2))], [1569,206,'1569/206'], 'Author arithmetic using paper per-query comparison counts; not FLOP/runtime/memory ratio or code validation')
    check('TS-02-parameter-gap', str(F('121.4')-F('85.9')), '71/2', 'Million parameters, author subtraction of Table1 values; distinct model capacities')
    check('TS-03-rounded-window-example', [str(48*F('8.5')),math.ceil(F(410)/F('8.5'))], ['408',49], 'Hypothetical nonoverlap fixed8.5s windows for exactly410s; paper uses rounded/average quantities, so this is not a claimed paper error')
    passed = all(row['passed'] for row in rows)
    result = {'scope':'Finite author arithmetic and read-only saved-source checks; no experiments rerun',
              'script':identity(Path(__file__)), 'sources':[identity(a_path),identity(b_path)],
              'checks':rows,'passed':passed,'count':len(rows),
              'media_or_model_execution':False,'new_performance_results':False}
    OUT.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    print(json.dumps({'passed':passed,'count':len(rows),'output':identity(OUT)},ensure_ascii=False))
    if not passed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
