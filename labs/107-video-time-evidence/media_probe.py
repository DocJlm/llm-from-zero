"""Run the frozen seven-route media plan, retaining every original output."""
from pathlib import Path
from fractions import Fraction as F
from datetime import datetime, timezone
import argparse
import hashlib
import json
import platform
import re
import shutil
import struct
import subprocess
import sys
import time
import traceback

LAB=Path(__file__).resolve().parent
ROOT=LAB.parents[1]


def check(ok, message):
    if not ok: raise AssertionError(message)


def identity(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def dump(p, obj):
    check(not p.exists(), 'Existing evidence file '+str(p))
    p.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))


def timestamp(frame, tb):
    check('pts' in frame, 'Original frame PTS absent; no best-effort substitution')
    return int(frame['pts'])*tb


class Run:
    def __init__(self, out, tools):
        self.out=out
        self.tools=tools
        self.commands=[]
        self.counter=0

    def command(self, argv, label):
        self.counter+=1
        base=self.out/'commands'/f'{self.counter:03d}-{label}'
        record={'label':label,'argv':argv,'started_at':datetime.now(timezone.utc).isoformat()}
        began=time.perf_counter()
        try:
            p=subprocess.run(argv,capture_output=True,timeout=40)
            stdout,stderr=p.stdout,p.stderr
            record['exit_code']=p.returncode
        except subprocess.TimeoutExpired as exc:
            # subprocess.run kills and waits for its own child before raising.
            stdout,stderr=exc.stdout or b'',exc.stderr or b''
            record.update(exit_code=None,timeout=True,child_terminal='killed_and_waited_by_subprocess_run')
        record['elapsed_seconds']=time.perf_counter()-began
        stdout_path=base.with_suffix('.stdout')
        stderr_path=base.with_suffix('.stderr')
        stdout_path.write_bytes(stdout);stderr_path.write_bytes(stderr)
        record.update(stdout=identity(stdout_path),stderr=identity(stderr_path))
        self.commands.append(record)
        dump(base.with_suffix('.json'),record)
        check(record['exit_code']==0,'Command failed: '+label+'; see original stderr')
        return stdout

    def ffprobe(self, path, label, extra):
        raw=self.command([self.tools['ffprobe'],'-v','error',*extra,'-of','json',str(path)],label)
        return json.loads(raw.decode('utf-8'))

    def ffmpeg(self, args, label):
        return self.command([self.tools['ffmpeg'],'-hide_banner','-nostdin','-n',*args],label)


def resolve_plan_args(case, out, tools):
    resolved=[]
    for value in case['argv']:
        if value in ('{ffmpeg}','{ffprobe}'):
            resolved.append(tools[value[1:-1]])
        elif value.startswith('{material:') and value.endswith('}'):
            name=value[len('{material:'):-1]
            check(re.fullmatch(r'[a-z0-9.-]+',name) is not None,'Unsafe material name')
            resolved.append(str(LAB/'materials-v1'/name))
        elif value.startswith('{output:') and value.endswith('}'):
            name=value[len('{output:'):-1]
            check(re.fullmatch(r'B\d\d\.(mkv|mp4|nut)',name) is not None,'Unsafe media name')
            resolved.append(str(out/name))
        else:
            resolved.append(value)
    return resolved


def inspect_encoded(run, case, plan, observations):
    name=case['id'];expected=case['expected'];media=run.out/case['output']
    folder=run.out/name;folder.mkdir()
    meta=run.ffprobe(media,name+'-metadata',['-show_streams','-show_format'])
    observations['metadata']=meta
    video=[s for s in meta['streams'] if s['codec_type']=='video']
    check(len(video)==1,'Exactly one expected video stream')
    stream=video[0];tb=F(stream['time_base'])
    check(stream['width']==plan['width'] and stream['height']==plan['height'],'Video dimensions')
    video_doc=run.ffprobe(media,name+'-video-frames',['-select_streams','v:0','-show_frames'])
    frames=video_doc['frames']
    times=[timestamp(f,tb) for f in frames]
    observations['video_frames']=video_doc
    observations['video_times']=list(map(str,times))
    check(len(frames)==expected['frames'],'Decoded video frame count')
    check(times==list(map(F,expected['video_times'])),'Decoded video presentation times')
    raw=folder/'decoded.rgb'
    run.ffmpeg(['-i',str(media),'-map','0:v:0','-fps_mode','passthrough','-pix_fmt','rgb24',
                '-c:v','rawvideo','-threads:v','1','-f','rawvideo',str(raw)],name+'-decode-rgb')
    actual=raw.read_bytes()
    reference=(LAB/'materials-v1'/expected['reference_raw']).read_bytes()
    stride=plan['frame_bytes']
    a,b=expected.get('reference_frame_slice',[0,len(reference)//stride])
    reference=reference[a*stride:b*stride]
    observations['decoded_raw']=identity(raw)
    check(len(actual)==len(reference)==expected['frames']*stride,'Complete raw pixel byte count')
    metrics=[];pixel_ok=True;lamp_frames=[]
    for i in range(expected['frames']):
        found=actual[i*stride:(i+1)*stride]
        wanted=reference[i*stride:(i+1)*stride]
        errors=[abs(x-y) for x,y in zip(found,wanted)]
        sse=sum(x*x for x in errors);maximum=max(errors,default=0)
        if expected['pixel_policy']=='exact':passed=found==wanted
        else:passed=maximum<=expected['max_abs_error'] and sse<=expected['max_frame_mse']*stride
        pixel_ok=passed and pixel_ok
        lit=found[(14*plan['width']+48)*3+1]>128
        if lit:lamp_frames.append(i)
        metrics.append({'index':i,'source_frame_id':expected['frame_ids'][i],
          'source_rgb_sha256':hashlib.sha256(wanted).hexdigest(),'decoded_rgb_sha256':hashlib.sha256(found).hexdigest(),
          'max_abs_error':maximum,'squared_error_sum':sse,'channel_values':stride,'mse_fraction':str(F(sse,stride)),
          'pixel_check_passed':passed,'authored_lamp_center_green_gt128':lit})
    observations['frame_metrics']=metrics
    observations['lamp_frame_indices']=lamp_frames
    duration_rows=[]
    for i,f in enumerate(frames):
        raw_duration=f.get('duration')
        duration=int(raw_duration)*tb if raw_duration is not None and int(raw_duration)>0 else None
        duration_rows.append({'index':i,'pts':str(times[i]),'raw_duration':raw_duration,
          'duration_seconds':str(duration) if duration is not None else None,
          'next_pts_delta':str(times[i+1]-times[i]) if i+1<len(times) else None,
          'authored_hold_duration':expected.get('authored_hold_durations',[None]*len(frames))[i]})
    observations['duration_observations']=duration_rows
    observations['format_duration']=meta.get('format',{}).get('duration')
    if 'terminal_marker' in expected:
        observations['terminal_marker']={'frame_index':len(frames)-1,'id':expected['terminal_marker'],
          'time':str(times[-1]),'retained_in_media':True,'logical_content_window':expected['logical_content_window']}
    check(pixel_ok,'Pixel equality/bounds; all frame metrics preserved')

    if expected.get('at_least_one_b_frame'):
        packets_doc=run.ffprobe(media,name+'-video-packets',['-select_streams','v:0','-show_packets'])
        packets=packets_doc['packets']
        pairs=[(int(p['pts'])*tb,int(p['dts'])*tb) for p in packets]
        b_count=sum(f.get('pict_type')=='B' for f in frames)
        nonmonotonic=any(pairs[i][0]<pairs[i-1][0] for i in range(1,len(pairs)))
        differing=any(p!=d for p,d in pairs)
        observations.update(video_packets=packets_doc,b_frame_count=b_count,
          packet_pts_not_monotonic=nonmonotonic,some_pts_ne_dts=differing,
          packet_times=[{'pts':str(p),'dts':str(d)} for p,d in pairs])
        check(b_count>0 and nonmonotonic and differing,'Real B frames and decode/presentation reordering')
        check(all(p>=d for p,d in pairs),'Packet presentation not before decode timestamp')

    if 'audio_reference' in expected:
        audio_streams=[s for s in meta['streams'] if s['codec_type']=='audio']
        check(len(audio_streams)==1,'Exactly one expected audio stream')
        audio=audio_streams[0];atb=F(audio['time_base'])
        check(int(audio['sample_rate'])==48000 and audio['channels']==1 and audio['codec_name']=='pcm_s16le',
              'Native PCM/rate/channels before raw decode; no corrective resampling')
        audio_doc=run.ffprobe(media,name+'-audio-frames',['-select_streams','a:0','-show_frames'])
        af=audio_doc['frames'];check(bool(af),'Decoded audio frames present')
        observations['audio_frames']=audio_doc
        first=timestamp(af[0],atb)
        check(first==F(expected['audio_first_time']),'Original audio first time')
        pcm=folder/'decoded.s16le'
        run.ffmpeg(['-i',str(media),'-map','0:a:0','-c:a','pcm_s16le','-f','s16le',str(pcm)],name+'-decode-pcm')
        pcm_bytes=pcm.read_bytes()
        original=(LAB/'materials-v1'/expected['audio_reference']).read_bytes()
        begin,end=expected['audio_sample_slice']
        wanted=original[begin*2:end*2]
        observations['decoded_pcm']=identity(pcm)
        check(pcm_bytes==wanted and len(pcm_bytes)==expected['audio_samples']*2,'All decoded PCM bytes and sample count')
        offset=0;audio_timing=[]
        for frame in af:
            got=timestamp(frame,atb);ideal=first+F(offset,48000)
            audio_timing.append({'offset_samples':offset,'samples':frame['nb_samples'],'pts_seconds':str(got),
                                 'sample_clock_seconds':str(ideal),'timestamp_error':str(got-ideal)})
            offset+=frame['nb_samples']
        observations['audio_timing']=audio_timing
        check(offset==expected['audio_samples'],'Audio frame sample accounting')
        check(all(abs(F(row['timestamp_error']))<=atb for row in audio_timing),'Audio packet time differs by at most one stream tick')
        active=[i for i,(value,) in enumerate(struct.iter_unpack('<h',pcm_bytes)) if value!=0]
        support=[min(active),max(active)+1] if active else None
        check(support==expected['signal_sample_interval'],'Actual nonzero PCM support')
        check(bool(lamp_frames),'Actual decoded lamp state present')
        signal=first+F(support[0],48000);lamp=times[lamp_frames[0]]
        observations['alignment']={'audio_first_time':str(first),'signal_sample_interval':support,
          'signal_absolute_start':str(signal),'lamp_absolute_start':str(lamp),'signal_minus_lamp':str(signal-lamp),
          'method':'Decoded authored pixel threshold and nonzero PCM, not a learned model'}
        for key in ['signal_absolute_start','lamp_absolute_start','signal_minus_lamp']:
            check(observations['alignment'][key]==expected[key],'Alignment '+key)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    if sys.flags.optimize:parser.error('optimized Python is excluded from this evidence runner')
    out=Path(args.output).resolve();allowed=(LAB/'results').resolve()
    if out==allowed or allowed not in out.parents:parser.error('output must be a new directory under this lab/results')
    if out.exists():parser.error('output already exists; refusing to overwrite evidence')
    freeze_path=ROOT/'research/video-media-freeze-acceptance-v1.json'
    freeze=json.loads(freeze_path.read_text(encoding='utf-8'))
    for item in freeze['frozen_files']:check(identity(ROOT/item['path'])==item,'Frozen identity '+item['path'])
    plan_path=LAB/'media-plan-v1.json';plan=json.loads(plan_path.read_text(encoding='utf-8'))
    tools={}
    for tool in plan['tools']:
        original = Path(tool['executable'])
        executable = str(original) if original.is_file() else shutil.which(tool['name'])
        check(executable is not None, 'Install the pinned binary on PATH: '+tool['name'])
        b=Path(executable).read_bytes()
        check(len(b)==tool['bytes'] and hashlib.sha256(b).hexdigest()==tool['sha256'],'Pinned tool binary '+tool['name'])
        tools[tool['name']]=executable
    out.mkdir(parents=True,exist_ok=False);(out/'commands').mkdir();(out/'previews').mkdir()
    for src,name in [(plan_path,'declared-plan.json'),(LAB/'MEDIA_SPEC_V1.md','execution-spec.md'),
                     (Path(__file__).resolve(),'probe-source.py')]:
        (out/name).write_bytes(src.read_bytes())
    run=Run(out,tools);rows=[];by_id={}
    report={'scope':'Actual local FFmpeg authored media encode/decode and timing checks; no model/GPU/playback',
      'started_at':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
      'script':identity(Path(__file__).resolve()),'freeze_receipt':identity(freeze_path),
      'frozen_files':freeze['frozen_files'],'tools':plan['tools'],'cases':rows,'previews':[]}
    for case in plan['cases']:
        row={'id':case['id'],'status':'pending','passed':False,'observations':{}}
        if any(not by_id[name]['passed'] for name in case['depends']):
            row.update(status='blocked_dependency',dependencies=case['depends'])
        else:
            try:
                stdout=run.command(resolve_plan_args(case,out,tools),case['id']+'-'+case['kind'])
                if case['kind']=='encode':
                    inspect_encoded(run,case,plan,row['observations'])
                else:
                    actual=json.loads(stdout.decode('utf-8'))
                    parent=by_id[case['expected']['source']]['observations']
                    source_stream=next(s for s in parent['metadata']['streams'] if s['codec_type']=='video')
                    tb=F(source_stream['time_base'])
                    times=[timestamp(f,tb) for f in actual.get('frames',[])]
                    start,end=map(F,case['expected']['precise_interval'])
                    all_times=list(map(F,parent['video_times']))
                    indices=[i for i,t in enumerate(all_times) if start<=t<end]
                    check(indices==case['expected']['precise_indices'],'Full-frame exact interval indices')
                    precise=[all_times[i] for i in indices]
                    row['observations'].update(raw_interval_probe=actual,actual_interval_times=list(map(str,times)),
                      precise_full_frame_indices=indices,precise_times=list(map(str,precise)),
                      interval_equals_precise=times==precise,policy=case['expected']['interval_probe_policy'])
                row.update(status='complete',passed=True)
            except Exception:
                row.update(status='failed',failure=traceback.format_exc())
        rows.append(row);by_id[case['id']]=row
        dump(out/(case['id']+'-check.json'),row)
    for name,indices in plan['preview']['frames'].items():
        raw=LAB/'materials-v1/cfr-13.rgb' if name=='original_cfr' else out/name/'decoded.rgb'
        for index in indices:
            preview={'source':name,'frame_index':index,'passed':False}
            try:
                check(raw.exists() and raw.stat().st_size>=(index+1)*plan['frame_bytes'],'Requested decoded preview frame exists')
                target=out/'previews'/f'{name}-{index:02d}.png'
                run.ffmpeg(['-f','rawvideo','-pixel_format','rgb24','-video_size','96x64','-framerate','25',
                   '-i',str(raw),'-vf',f'select=eq(n\\,{index})','-frames:v','1','-fps_mode','passthrough',
                   '-c:v','png','-threads:v','1',str(target)],f'preview-{name}-{index}')
                preview.update(passed=True,file=identity(target))
            except Exception:
                preview['failure']=traceback.format_exc()
            report['previews'].append(preview)
    report['commands']=run.commands
    report['codec_suite_passed']=all(r['passed'] for r in rows)
    report['previews_complete']=all(r['passed'] for r in report['previews'])
    report['visual_review_complete']=False
    report['passed']=report['codec_suite_passed'] and report['previews_complete']
    report['finished_at']=datetime.now(timezone.utc).isoformat()
    report['artifacts']=[identity(p) for p in sorted(out.rglob('*')) if p.is_file()]
    dump(out/'report.json',report)
    print(json.dumps({'passed':report['passed'],'routes_passed':sum(r['passed'] for r in rows),
      'routes_total':len(rows),'previews_complete':report['previews_complete'],
      'failed':[r['id'] for r in rows if not r['passed']],'output':str(out)},ensure_ascii=False))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
