"""Inspect the book's Lab106 and Lab108 downloads with the Python standard library."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
import math
import os
from pathlib import Path
import struct
import subprocess
from zipfile import ZipFile

# Identify the exact supported editions before reading any members, including nested arrays.
SPEECH = 'speech-generation'
CHAIN = 'cifar-native-sampling'
PACKS = {
    SPEECH: (800462, 'd6bce1f525d6409d7f4c17a96618843017d518725abaea85b5069e94528d8ba2'),
    CHAIN: (2181583, '56a31077acb76826160ed2a31c790a41e8d027ae21c0304747fa452648f35e10'),
}
REVIEW = 'research/first-edition-review/'
PUBLIC = 'docs/public/labs/'


def sha(raw):
    return sha256(raw).hexdigest()


def need(condition, label):
    if not condition:
        raise ValueError(label)


def voices(fetch, members):
    folder = REVIEW + 'part16-voice-record/'
    media = PUBLIC + 'generated-speech/'
    lesson = json.loads(fetch(folder + 'lesson.json'))
    rows = json.loads(fetch(folder + 'trials.json'))['trials']
    trials = {r['id']: r for r in rows}
    asr = json.loads(fetch(folder + 'roundtrip.json'))['rows']
    transcripts = {r['id']: r for r in asr}
    need(len(transcripts) == len(asr) == 32, '听写条目不符')
    need(not any(n.lower().endswith(('.flac', '.wav', '.pcm', '.mp3', '.ogg', '.pt')) for n in members),
         '实验包不应含声音或权重')
    need(len(rows) == len(trials) == 204 and lesson['sample_rate'] == 24000, '语音清单与版本不符')
    wave_ids = defaultdict(list)
    for r in rows:
        if r['status'] == 'generated':
            wave_ids[r['wav_sha256']].append(r['id'])
        else:
            need(r['status'] == 'blocked' and not r.get('wav_sha256'), r['id'])
    sounds, stopped, seen, covered = {}, [], set(), set()
    examples = {}
    for sample in lesson['samples']:
        for option in sample['variants']:
            key = option['id']
            r = trials[key]
            need(key not in seen and option['status'] == r['status'], key)
            seen.add(key)
            need(r['material'] == sample['id'], key)
            need(sample['voice'] == r['voice'] and sample['text'] == r['plan']['text'], key)
            need(option['phonemes'] == r['plan']['phonemes'] and option['speed'] == r['speed'], key)
            if r['status'] == 'blocked':
                need('file' not in option, key)
                stopped.append(key)
                continue
            filename = option['file']
            path = media + filename
            need(filename == key + '.flac' and path not in sounds, filename)
            transcription = transcripts[key]
            checksum = option['file_sha256']
            need(transcription['status'] == 'transcribed' and transcription['file_sha256'] == checksum, key)
            need(transcription['script'] == sample['text'] and transcription['speed'] == r['speed'], key)
            samples = r['samples']
            chunks = [part['samples'] for part in r['chunks']]
            need(chunks == option['chunk_samples'] and sum(chunks) == samples == option['samples'], key)
            need(all(c['samples'] == 600 * sum(c['duration_units']) for c in r['chunks']), key)
            need(samples / 24000 == r['seconds'] == option['seconds'], filename)
            ids = wave_ids[r['wav_sha256']]
            need(all(trials[i]['pcm_sha256'] == r['pcm_sha256'] for i in ids), key)
            sounds[path] = checksum
            covered.update(ids)
            examples[filename] = dict(voice=r['voice'], samples=samples, wav_requests=ids)
    need(seen == set(transcripts) and len(set(sounds.values())) == 29, '历史声音摘要与听写不符')
    need(all(transcripts[k]['status'] == 'no_waveform' for k in stopped), '未合成请求不应有听写')
    generated = sum(map(len, wave_ids.values()))
    need((generated, len(wave_ids), len(sounds), len(covered), len(stopped)) == (195, 62, 29, 94, 3),
         '请求与文件分组不符')
    source = json.loads(fetch('research/manifests/part16-kokoro-fixed.json'))
    need(source['revision'] in fetch(media + 'CREDITS.txt').decode('utf8'), '模型版本不符')
    return dict(model=source['repo'], revision=source['revision'], model_card=source['model_card'],
                requests=len(rows), generated=generated, original_wavs=len(wave_ids), blocked=len(rows)-generated,
                archived_flac_digests=len(sounds), distributed_clips=0, represented_requests=len(covered), lesson_blocked=stopped,
                by_voice=dict(Counter(i['voice'] for i in examples.values())), files=examples)


F32 = struct.Struct('<f')
ARRAY = struct.Struct('<3072f')


def as_float32(value):
    return F32.unpack(F32.pack(value))[0]


def array_bytes(raw):
    # Only this book's C-contiguous little-endian float32 (1,3,32,32) arrays.
    need(raw[:8] == b'\x93NUMPY\x01\x00', '不是本实验使用的 NPY v1 数组')
    start = 10 + int.from_bytes(raw[8:10], 'little')
    need(raw[10:start].strip() == b"{'descr': '<f4', 'fortran_order': False, 'shape': (1, 3, 32, 32), }",
         '数组形状、布局或精度不符')
    need(len(raw) == start + ARRAY.size, '数组长度不符')
    return raw[start:]


def display_bytes(raw):
    # Round after each float32 operation. Arrange output by pixel, then by channel.
    values = ARRAY.unpack(raw)
    need(all(map(math.isfinite, values)), '输入含非有限值')
    def channel(x):
        unit = as_float32(as_float32(x / 2) + 0.5)
        return round(as_float32(min(1.0, max(0.0, unit)) * 255))
    return bytes(channel(values[c * 1024 + i]) for i in range(1024) for c in range(3))


def images(fetch, members):
    folder = REVIEW + 'part16-c-native/'
    routes = json.loads(fetch(folder + 'lesson.json'))['routes']
    source = json.loads(fetch(folder + 'C01-assets/report.json'))
    inputs = json.loads(fetch(REVIEW + 'part16-c-inputs.json'))
    weights, = [r for r in inputs if r['file'].endswith('.safetensors')]
    need(weights['sha256'] == source['weight_sha256'], '模型权重标识不符')
    counters, starts, pictures = {}, defaultdict(set), set()
    groups = defaultdict(list)
    arrays_by_rgb = defaultdict(set)
    for route, steps in [('ddpm1000', 1000), ('ddim100', 100), ('ddim50', 50)]:
        base = folder + 'samples/C02-' + route + '/'
        plan = json.loads(fetch(base + 'plan.json'))
        times = plan['times']
        need(plan['weights'] == source['weight_sha256'] and plan['configs'] == source['model_configs'], route)
        need(times == list(range(999, -1, -(1000 // steps))), route)
        need(plan['targets'] == times[1:] + [-1] and [v['slot'] for v in routes[route]] == list(range(4)), route)
        for sample in routes[route]:
            slot = sample['slot']
            prefix = base + f'slot-{slot:02d}/'
            report = json.loads(fetch(prefix + 'report.json'))
            need(report['seed'] == sample['seed'] and report['model_calls'] == steps, prefix)
            trace_bytes = fetch(prefix + 'trace.json')
            need(sha(trace_bytes) == report['files']['trace.json'], prefix)
            trace = json.loads(trace_bytes)
            need([r['t'] for r in trace] == times and sample['times'][-1] == times[-1], prefix)
            need([r['target'] for r in trace] == plan['targets'], prefix)
            data = fetch(prefix + 'states.npz')
            need(sha(data) == report['files']['states.npz'], prefix)
            final = prefix + 'image.png'
            need(sha(fetch(final)) == report['files']['image.png'], final)
            pictures.add(final)
            expected = {'final'} | {f'{kind}_{t}' for t in sample['times'] for kind in ('state', 'clean')}
            need(len(expected) == 13 and expected == sample['frames'].keys(), prefix)
            with ZipFile(BytesIO(data)) as arrays:
                initial = sha(array_bytes(arrays.read('initial.npy')))
                need(initial == report['initial_sha256'] == sample['initial_sha256'], prefix)
                starts[slot].add(initial)
                # A trace row holds the result of the step. A state image shows its input.
                incoming = dict(zip(times, [initial] + [step['state_sha256'] for step in trace[:-1]]))
                need(trace[-1]['state_sha256'] == report['raw_sha256'], prefix)
                for name, frame in sample['frames'].items():
                    raw = array_bytes(arrays.read(name + '.npy'))
                    need(frame['file'] == f'{route}-{slot}-{name}.png', name)
                    pixels = sha(display_bytes(raw))
                    need(pixels == frame['pixel_sha256'], frame['file'])
                    if name == 'final':
                        need(sha(raw) == report['raw_sha256'] and pixels == report['pixel_sha256'], prefix)
                    if name.startswith('state_'):
                        need(incoming[int(name[6:])] == sha(raw), frame['file'])
                    groups[pixels].append(frame['file'])
                    arrays_by_rgb[pixels].add(sha(raw))
        counters[route] = dict(steps=steps, last=times[-1])
    need(set(counters) == set(routes) and all(len(s) == 1 for s in starts.values()), '起点或路线不符')
    need(pictures == {n for n in members if n.lower().endswith('.png')}, '下载件中的 PNG 数量不符')
    locations = sum(map(len, groups.values()))
    need((locations, len(groups), len(pictures)) == (156, 128, 12), '图像数量不符')
    return dict(weights=weights['url'], routes=counters, displayed=locations, distinct_rgb=len(groups),
                packaged_pngs=len(pictures), trace_steps=sum(len(routes[name]) * x['steps'] for name, x in counters.items()),
                group_sizes=dict(Counter(map(len, groups.values()))),
                same_rgb_different_arrays=sum(len(s) > 1 for s in arrays_by_rgb.values()),
                same_pixels=sorted(sorted(v) for v in groups.values() if len(v) > 1))


def verify(raw):
    identity = (len(raw), sha(raw))
    name = next((key for key, value in PACKS.items() if value == identity), None)
    need(name is not None, '文件与当前两份实验包都不匹配。请保留原件，先核对版本和下载是否完整。')
    with ZipFile(BytesIO(raw)) as archive:
        prefix = name + '/'
        members = [n[len(prefix):] for n in archive.namelist() if n.startswith(prefix)]
        need(len(members) == len(set(members)) == len(archive.namelist()), '包内目录不符')
        def fetch(path):
            return archive.read(prefix + path)
        result = (voices if name == SPEECH else images)(fetch, members)
    return dict(package=name, sha256=identity[1], **result)


def from_git():
    root = Path(__file__).resolve().parents[1]
    def git(*args):
        return subprocess.check_output(['git', '--no-optional-locks', *args], cwd=root,
                                      env=dict(os.environ, GIT_NO_LAZY_FETCH='1'))
    pin = git('rev-parse', '--verify', 'HEAD^{commit}').decode().strip()
    for name, (size, _) in PACKS.items():
        obj = pin + ':' + PUBLIC + name + '/' + name + '.zip'
        need(int(git('cat-file', '-s', obj)) == size, 'Git 里的实验包大小和脚本登记的版本不一致')
        yield git('cat-file', 'blob', obj)


def local_files(files):
    for path in files:
        need(path.is_file(), '找不到指定的 ZIP 文件')
        with path.open('rb') as f:
            yield f.read(max(n for n, _ in PACKS.values()) + 1)


def main():
    parser = argparse.ArgumentParser(description='离线复核 Lab106 与 Lab108。无需解压、模型权重或第三方 Python 包。')
    parser.add_argument('files', type=Path, nargs='*', help='已下载的实验 ZIP。省略时从本地 Git 已提交的版本读取。')
    parser.add_argument('--json', action='store_true', help='列出完整的请求分组或像素分组')
    args = parser.parse_args()
    try:
        rows = [verify(raw) for raw in (local_files(args.files) if args.files else from_git())]
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as e:
        parser.exit(1, f'核对未完成。{e}\n')
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return
    for r in rows:
        if r['package'] == SPEECH:
            print(f"Lab106  请求 {r['requests']} 次，生成 {r['generated']} 次，原 WAV 分成 {r['original_wavs']} 组。")
            print(f"包内只保留 {r['archived_flac_digests']} 份历史 FLAC 的摘要，对应原试验中的 {r['represented_requests']} 次请求。")
            print('历史 D03-0011.flac 对应', '、'.join(r['files']['D03-0011.flac']['wav_requests']))
        else:
            print(f"Lab108  下载包有 {r['packaged_pngs']} 张 PNG，可从数组复算 {r['displayed']} 个展示位置，共 {r['distinct_rgb']} 组像素。")
            print('同一组像素的例子', '、'.join(r['same_pixels'][0]))


if __name__ == '__main__':
    main()
