"""Count complete 25 ms windows, then the positions reserved by the fixed Phi-4 audio frontend."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import wave


def ledger(samples, rate):
    if rate not in (8000, 16000):
        raise ValueError('请先按时长重采样至 8000 或 16000 Hz，再读取转换后的实际采样点数')
    window, hop = rate // 40, rate // 100
    if samples < window:
        raise ValueError(f'至少需要一个完整窗口，即 {window} 个采样点')
    frames = 1 + (samples - window) // hop
    final_start = (frames - 1) * hop
    return dict(samples=samples, rate=rate, duration_seconds=str(Fraction(samples,rate)),
                window=window, hop=hop, frames=frames,
                final_frame=[final_start,final_start+window], unused_tail=samples-final_start-window,
                audio_positions=(frames+7)//8)


def pcm_header(path):
    with wave.open(str(path),'rb') as stream:
        if stream.getsampwidth()!=2 or stream.getcomptype()!='NONE':
            raise ValueError('请使用 PCM16 WAV')
        return stream.getnframes(),stream.getframerate()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='一段录音占多少声学帧和语言输入位置')
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--wav',type=Path)
    source.add_argument('--samples',type=int)
    parser.add_argument('--rate',type=int)
    args=parser.parse_args()
    if args.wav and args.rate is not None:
        parser.error('WAV 的采样率由文件头读取')
    try:
        default_rate = 16000 if args.rate is None else args.rate
        n,rate=pcm_header(args.wav) if args.wav else (args.samples,default_rate)
        result=ledger(n,rate)
    except (OSError, ValueError, wave.Error, EOFError) as exc:
        parser.error(str(exc))
    print(json.dumps(result,indent=2))
