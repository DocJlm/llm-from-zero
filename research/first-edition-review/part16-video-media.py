"""Render reader previews from verified B01 FFV1 pixels and check the browser transcode."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/107-video-time-evidence"
HERE = Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main(out):
    out.mkdir(parents=True, exist_ok=False)
    record=json.loads((HERE/"part16-video-record/inputs.json").read_bytes())
    source=LAB/"results/media-first-v1/B01.mkv"
    assert sha(source.read_bytes())==record["source_sha256"]
    raw=subprocess.check_output(["ffmpeg","-v","error","-nostdin","-i",str(source),"-f","rawvideo","-pix_fmt","rgb24","pipe:1"])
    assert sha(raw)==record["decoded_rgb_sha256"]
    frames=np.frombuffer(raw,dtype=np.uint8).reshape(13,64,96,3)
    images={}
    for pixels,row in zip(frames,record["frames"],strict=True):
        name=row["content_id"]
        assert pixels.tobytes()==(LAB/"materials-v1/states"/(name+".rgb")).read_bytes()
        if name not in images:
            file=out/(name+".png")
            Image.fromarray(pixels).save(file)
            with Image.open(file) as back:
                assert np.array_equal(np.asarray(back.convert("RGB")),pixels)
            images[name]=dict(file=file.name,pixel_sha256=sha(pixels.tobytes()),png_sha256=sha(file.read_bytes()))
    film=out/"B01-preview.mp4"
    subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-i",str(source),"-an","-map_metadata","-1",
                    "-vf","scale=384:256:flags=neighbor","-c:v","libx264","-threads","1","-crf","14",
                    "-pix_fmt","yuv420p","-movflags","+faststart",str(film)],check=True)
    result=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames",
         "-show_entries","frame=pts_time,duration_time","-of","json",str(film)]))
    times=[round(float(f["pts_time"])*1000) for f in result["frames"]]
    assert times==[int(r["pts_tick"]) for r in record["frames"]]
    check=subprocess.check_output(["ffmpeg","-v","error","-nostdin","-i",str(film),"-vf","scale=96:64:flags=area",
                                  "-f","rawvideo","-pix_fmt","rgb24","pipe:1"])
    decoded=np.frombuffer(check,dtype=np.uint8).reshape(frames.shape).astype(float)
    originals={r["content_id"]:p.astype(float) for r,p in zip(record["frames"],frames)}
    nearest=[min(originals,key=lambda k:float(((f-originals[k])**2).mean())) for f in decoded]
    assert nearest==[r["content_id"] for r in record["frames"]]
    report=dict(images=images,preview=dict(file=film.name,sha256=sha(film.read_bytes()),pts_ms=times,
                decoded_nearest_states=nearest,codec="H.264 yuv420p; 4x nearest-neighbor preview only"),
                source=record["source_sha256"],scope="Original book material. PNG files are lossless. Model input came from FFV1, before the display transcode.")
    (out/"media.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    (out/"CREDITS.txt").write_text("蓝卡、方框、绿灯与原始帧序列均为本书原创。PNG 由 Lab107 的 FFV1 原片解码；MP4 为网页预览转码。\n",encoding="utf8")
    print(len(images),times)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    main(parser.parse_args().out)
