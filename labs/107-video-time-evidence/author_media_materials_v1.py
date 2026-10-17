"""Create original RGB/PCM materials and a declared seven-route media plan.

No media encoder, decoder, probe, model, or network operation is run here.
"""
from pathlib import Path
from fractions import Fraction
import hashlib
import json
import struct

LAB=Path(__file__).resolve().parent
ROOT=LAB.parents[1]
DEST=LAB/'materials-v1'
PLAN=LAB/'media-plan-v1.json'
W,H=96,64


def identity(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def draw(card, lit):
    data=bytearray(bytes((242,244,247))*(W*H))
    def rect(x0,y0,x1,y1,color):
        line=bytes(color)*(x1-x0)
        for y in range(y0,y1):
            data[(y*W+x0)*3:(y*W+x1)*3]=line
    rect(36,26,60,52,(70,78,90))
    rect(38,28,58,50,(242,244,247))
    rect(42,8,54,20,(70,78,90))
    rect(44,10,52,18,(44,196,112) if lit else (42,54,64))
    x={'left':8,'slot':40,'right':72}[card]
    rect(x,32,x+16,48,(42,112,220))
    rect(x+3,36,x+13,38,(240,248,255))
    rect(x+3,42,x+13,44,(240,248,255))
    return bytes(data)


def main():
    if DEST.exists() or PLAN.exists(): raise SystemExit('Existing v1 materials refused.')
    DEST.mkdir()
    (DEST/'states').mkdir()
    states={name:draw(card,lit) for name,card,lit in [
        ('left-dark','left',False),('slot-dark','slot',False),
        ('slot-light','slot',True),('right-dark','right',False)]}
    for name,data in states.items(): (DEST/'states'/f'{name}.rgb').write_bytes(data)
    mapping=dict(zip(['F0','F1','F2','F3','F4','F5','F6'],
                     ['left-dark','slot-dark','slot-light','slot-dark','right-dark','right-dark','right-dark']))
    mapping['E0']='right-dark'
    cfr=['F0','F1','F1','F2','F3','F3','F3','F3','F4','F4','F5','F6','F6']
    vfr=['F0','F1','F2','F3','F4','F5','F6','E0']
    for name,sequence in [('cfr-13.rgb',cfr),('vfr-8.rgb',vfr)]:
        (DEST/name).write_bytes(b''.join(states[mapping[f]] for f in sequence))
    samples=[0]*26880
    for i in range(8160,9120): samples[i]=8192 if ((i-8160)//24)%2==0 else -8192
    (DEST/'signal-48000-mono.s16le').write_bytes(struct.pack('<'+str(len(samples))+'h',*samples))

    ff=['{ffmpeg}','-hide_banner','-nostdin','-n','-filter_threads','1']
    raw=['-f','rawvideo','-pixel_format','rgb24','-video_size','96x64','-framerate','25']
    lossless=['-c:v','ffv1','-level','3','-pix_fmt','bgr0','-threads:v','1',
              '-fps_mode','passthrough','-enc_time_base:v','1/1000']
    times=[1000,1040,1120,1160,1320,1400,1440,1520]
    expression=str(times[-1])
    for i in range(len(times)-2,-1,-1): expression=f'if(eq(N,{i}),{times[i]},{expression})'
    source_cfr='{material:cfr-13.rgb}'
    source_vfr='{material:vfr-8.rgb}'
    source_audio='{material:signal-48000-mono.s16le}'
    cfr_times=[str(Fraction(i,25)) for i in range(13)]
    cases=[
      {'id':'B01','kind':'encode','depends':[],
       'argv':ff+raw+['-i',source_cfr,'-an']+lossless+['{output:B01.mkv}'],
       'output':'B01.mkv','expected':{'frames':13,'video_times':cfr_times,'frame_ids':cfr,
          'pixel_policy':'exact','reference_raw':'cfr-13.rgb','actual_durations':'record_only'}},
      {'id':'B02','kind':'encode','depends':[],
       'argv':ff+['-copyts']+raw+['-i',source_vfr,'-an','-vf',f"settb=1/1000,setpts='{expression}'"]+
              lossless+['-avoid_negative_ts','disabled','{output:B02.mkv}'],
       'output':'B02.mkv','expected':{'frames':8,'video_times':[str(Fraction(t,1000)) for t in times],
          'frame_ids':vfr,'pixel_policy':'exact','reference_raw':'vfr-8.rgb',
          'logical_content_window':['1','38/25'],'terminal_marker':'E0',
          'authored_hold_durations':['1/25','2/25','1/25','4/25','2/25','1/25','2/25',None],
          'actual_durations':'record_and_compare_to_authored_not_assume_equal'}},
      {'id':'B03','kind':'encode','depends':[],
       'argv':ff+raw+['-i',source_cfr,'-an','-c:v','libx264rgb','-pix_fmt','rgb24',
              '-qp','12','-preset','medium','-bf','2','-g','30',
              '-x264-params','b-adapt=0:scenecut=0:b-pyramid=none','-threads:v','1',
              '-fps_mode','passthrough','-video_track_timescale','1000','{output:B03.mp4}'],
       'output':'B03.mp4','expected':{'frames':13,'video_times':cfr_times,'frame_ids':cfr,
          'pixel_policy':'bounded','reference_raw':'cfr-13.rgb','max_abs_error':32,'max_frame_mse':36,
          'at_least_one_b_frame':True,'packet_pts_not_monotonic':True,'some_pts_ne_dts':True}},
      {'id':'B04','kind':'encode','depends':[],
       'argv':ff+['-copyts','-itsoffset','1']+raw+['-i',source_cfr,
              '-itsoffset','0.95','-f','s16le','-ar','48000','-ac','1','-i',source_audio,
              '-map','0:v:0','-map','1:a:0']+lossless+
              ['-c:a','pcm_s16le','-ar','48000','-ac','1','-avoid_negative_ts','disabled','{output:B04.nut}'],
       'output':'B04.nut','expected':{'frames':13,'video_times':[str(1+Fraction(i,25)) for i in range(13)],
          'frame_ids':cfr,'pixel_policy':'exact','reference_raw':'cfr-13.rgb',
          'audio_reference':'signal-48000-mono.s16le','audio_sample_slice':[0,26880],
          'audio_first_time':'19/20','audio_samples':26880,'signal_sample_interval':[8160,9120],
          'signal_absolute_start':'28/25','lamp_absolute_start':'28/25','signal_minus_lamp':'0'}},
      {'id':'B05','kind':'encode','depends':['B04'],
       'argv':ff+['-copyts','-i','{output:B04.nut}','-map','0:v:0','-map','0:a:0',
              '-vf','setpts=PTS-STARTPTS','-af','asetpts=PTS-STARTPTS']+lossless+
              ['-c:a','pcm_s16le','-ar','48000','-ac','1','-avoid_negative_ts','disabled','{output:B05.nut}'],
       'output':'B05.nut','expected':{'frames':13,'video_times':cfr_times,
          'frame_ids':cfr,'pixel_policy':'exact','reference_raw':'cfr-13.rgb',
          'audio_reference':'signal-48000-mono.s16le','audio_sample_slice':[0,26880],
          'audio_first_time':'0','audio_samples':26880,'signal_sample_interval':[8160,9120],
          'signal_absolute_start':'17/100','lamp_absolute_start':'3/25','signal_minus_lamp':'1/20'}},
      {'id':'B06','kind':'encode','depends':['B04'],
       'argv':ff+['-copyts','-i','{output:B04.nut}','-map','0:v:0','-map','0:a:0',
              '-vf','trim=start=1.10:end=1.35,settb=1/1000,setpts=PTS-1100',
              '-af','asettb=1/48000,atrim=start_pts=52800:end_pts=64800,asetpts=PTS-52800']+lossless+
              ['-c:a','pcm_s16le','-ar','48000','-ac','1','-avoid_negative_ts','disabled','{output:B06.nut}'],
       'output':'B06.nut','expected':{'frames':6,'video_times':[str(Fraction(1+2*i,50)) for i in range(6)],
          'frame_ids':cfr[3:9],'pixel_policy':'exact','reference_raw':'cfr-13.rgb','reference_frame_slice':[3,9],
          'audio_reference':'signal-48000-mono.s16le','audio_sample_slice':[7200,19200],
          'audio_first_time':'0','audio_samples':12000,'signal_sample_interval':[960,1920],
          'signal_absolute_start':'1/50','lamp_absolute_start':'1/50','signal_minus_lamp':'0',
          'actual_video_tail_and_format_duration':'record_not_force_0.25'}},
      {'id':'B07','kind':'interval_probe','depends':['B03'],
       'argv':['{ffprobe}','-v','error','-select_streams','v:0','-read_intervals','0.18%+0.10',
               '-show_frames','-of','json','{output:B03.mp4}'],
       'expected':{'source':'B03','precise_interval':['9/50','7/25'],'precise_indices':[5,6],
                   'interval_probe_policy':'record_actual_frames_and_difference_no_exact_seek_claim'}},
    ]
    runtime=json.loads((ROOT/'research/manifests/multimodal-video-timing-primary-v1.json').read_text(encoding='utf-8'))['runtime']
    for item in runtime:
        b=Path(item['executable']).read_bytes()
        assert len(b)==item['bytes'] and hashlib.sha256(b).hexdigest()==item['sha256']
    plan={'schema_version':1,'scope':'Original media execution plan, declared before encoding/decoding','actual_results':None,
          'width':W,'height':H,'pixel_format':'rgb24','frame_bytes':W*H*3,'frame_state_map':mapping,
          'cfr_frame_ids':cfr,'vfr_frame_ids':vfr,'audio':{'rate':48000,'channels':1,'format':'s16le','samples':26880,
            'signal_interval':[8160,9120],'period_samples':48,'half_period_samples':24,'amplitude':8192},
          'cases':cases,'tools':runtime,'material_files':[identity(p) for p in sorted(DEST.rglob('*')) if p.is_file()],
          'A_material_identity':identity(LAB/'timeline-inputs-v1.json'),
          'preview':{'format':'PNG from recorded raw RGB','frames':{'original_cfr':[0,3,8],'B01':[3],'B02':[2],'B03':[3],'B04':[3],'B05':[3],'B06':[0]},
                     'note':'Visual data export, not model image generation; never a substitute for byte/time checks.'}}
    PLAN.write_bytes((json.dumps(plan,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'cases':len(cases),'material_files':len(plan['material_files']),
                      'raw_video_frames':[13,8],'audio_samples':26880,'media_codec_executed':False}))


if __name__=='__main__':main()
