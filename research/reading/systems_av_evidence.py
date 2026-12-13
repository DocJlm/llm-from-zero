"""Verify local audiovisual files without substituting decode success for a viewing record."""
import json
import posixpath
import re
import subprocess
from urllib.parse import unquote

from systems_media_evidence import digest, local, verified


def av_links(path, raw, target):
    """Direct local Markdown file links outside image syntax, not a general link crawler."""
    for j, line in enumerate(raw.decode('utf-8-sig').splitlines(), 1):
        for href in re.findall(r'(?<!!)\[[^\]]*\]\(([^)]+)\)', line):
            part = unquote(href.strip().strip('<>').split('#')[0].split('?')[0])
            if '://' in part or part.startswith('//'):
                continue
            name = posixpath.normpath(posixpath.join(posixpath.dirname(path), part)).lstrip('/')
            if name == target:
                yield dict(path=path, line=j)


def inspect_av(row):
    raw = verified(row)
    path = local(row)
    probe = ['ffprobe', '-v', 'error', '-protocol_whitelist', 'file,pipe']
    streams = json.loads(subprocess.check_output([
        *probe, '-show_entries', 'stream=index,codec_type,codec_name,width,height,nb_frames,sample_rate,'
        'channels,duration,avg_frame_rate', '-of', 'json', str(path)]))['streams']
    report = dict(path=row['path'], git=row['blob_sha'], sha256=digest(raw), bytes=len(raw), streams=streams,
                  decoder=subprocess.check_output(['ffmpeg', '-version']).decode().split()[2])
    base = ['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-protocol_whitelist', 'file,pipe', '-i', str(path)]
    kinds = [s['codec_type'] for s in streams]
    if 'video' in kinds:
        decoded = json.loads(subprocess.check_output([
            *probe, '-select_streams', 'v:0', '-show_entries', 'frame=pts_time', '-of', 'json', str(path)]))
        stamps = [x['pts_time'] for x in decoded['frames']]
        assert stamps and all(float(a) <= float(b) for a, b in zip(stamps, stamps[1:]))
        report['video'] = dict(frames=len(stamps), first=stamps[0], last=stamps[-1],
                               pts_sha256=digest('\n'.join(stamps).encode()))
    if 'audio' in kinds:
        pcm = subprocess.check_output([*base, '-map', '0:a:0', '-ac', '1', '-ar', '16000', '-f', 's16le', 'pipe:1'])
        assert len(pcm) > 0 and len(pcm) % 2 == 0
        report['audio'] = dict(pcm='mono s16le 16000 Hz', samples=len(pcm)//2, sha256=digest(pcm))
    return report
