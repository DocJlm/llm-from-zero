"""Independent pixel/trajectory scorer. Does not import renderer or neural model."""
from pathlib import Path
import numpy as np
from PIL import Image
from protocol import SPEC,safe_path,file_sha
def read_png(path,expected_sha=None):
    path=Path(path)
    if expected_sha is not None and file_sha(path)!=expected_sha:raise ValueError('PNG digest mismatch')
    with Image.open(path) as image:
        if image.format!='PNG' or image.mode!='RGB' or image.size!=(32,32):raise ValueError('expected a 32x32 RGB PNG')
        image.load();return np.array(image,dtype=np.uint8)
def read_frames(root,paths,hashes=None):
    if type(paths) is not list or len(paths)!=13:raise ValueError('exactly 13 frame paths required')
    if len(set(paths))!=13:raise ValueError('frame paths must be distinct; equal pixel contents may use distinct paths')
    if hashes is not None and (type(hashes) is not list or len(hashes)!=13):raise ValueError('frame digest count mismatch')
    return np.stack([read_png(safe_path(root,p),None if hashes is None else hashes[i]) for i,p in enumerate(paths)])
def template(shape):
    if type(shape)is not int or shape not in [0,1]:raise ValueError('bad shape')
    rows=SPEC['boat_rows'];array=np.array([[s=='#' for s in row] for row in rows],dtype=bool)
    return array if shape==0 else np.fliplr(array)
def locate(frame,color,shape):
    delta=np.abs(frame.astype(np.int16)-np.array(SPEC['colors'][color],dtype=np.int16))
    selected=delta.max(-1)<=SPEC['score_color_tolerance'];ys,xs=np.nonzero(selected);n=int(selected.sum())
    if n!=19:return None,selected
    x0,x1,y0,y1=int(xs.min()),int(xs.max()),int(ys.min()),int(ys.max())
    if (x1-x0+1,y1-y0+1)!=(7,5):return None,selected
    if not np.array_equal(selected[y0:y1+1,x0:x1+1],template(shape)):return None,selected
    return [x0+3,y0+2],selected
def turn_event(track,horizontal,vertical,marker_x,start_y):
    if len(track)!=13 or any(x is None for x in track):return False,None
    a=np.asarray(track,dtype=int);d=np.diff(a,axis=0)
    for k in [4,8]:
        if np.all(d[:k]==[horizontal,0]) and np.all(d[k:]==[0,vertical]) and a[k,0]==marker_x and a[k,1]==start_y:return True,k
    return False,None
def invalid(reason):
    return {'protocol_valid':False,'error':str(reason),'first_source_exact':False,'appearance_all':False,'background_all':False,'turn_order':False,'path_exact':False,'strict_success':False,'valid_localized_frames':0,'valid_localized_future_frames':0,'centers':None,'observed_turn_frame':None,'future_rgb_mae':None,'location_mae_valid_only':None,'background_max_error_valid_only':None}
def score_clip(prediction,truth,source,background,target):
    if not isinstance(prediction,np.ndarray) or prediction.dtype!=np.uint8 or prediction.shape!=(13,32,32,3):return invalid('prediction must be uint8 [13,32,32,3]')
    if source.shape!=(32,32,3) or background.shape!=(32,32,3) or target.shape!=prediction.shape:raise ValueError('bad scorer reference shapes')
    track=[];background_ok=[];bg_errors=[];location=[]
    for f,frame in enumerate(prediction):
        center,candidates=locate(frame,truth['color'],truth['shape']);track.append(center)
        if center is not None and f>0:location.append(float(np.abs(np.asarray(center)-truth['centers'][f]).sum()))
        # Exclude at most 40 plausible boat pixels. A canvas painted boat-color cannot hide background errors.
        if int(candidates.sum())>40:background_ok.append(False)
        else:
            error=int(np.abs(frame.astype(np.int16)-background.astype(np.int16))[~candidates].max());bg_errors.append(error);background_ok.append(error<=SPEC['score_background_tolerance'])
    motion,k=turn_event(track,truth['horizontal'],truth['vertical'],truth['marker_x'],truth['start'][1])
    first=bool(np.array_equal(prediction[0],source));appearance=all(c is not None for c in track);path=appearance and track==truth['centers'];bg=all(background_ok)
    return {'protocol_valid':True,'error':None,'first_source_exact':first,'appearance_all':appearance,'background_all':bg,'turn_order':bool(motion),'path_exact':bool(path),'strict_success':bool(first and appearance and bg and motion and path),'valid_localized_frames':sum(c is not None for c in track),'valid_localized_future_frames':sum(c is not None for c in track[1:]),'centers':track,'observed_turn_frame':k,'future_rgb_mae':float(np.abs(prediction[1:].astype(np.float64)-target[1:]).mean()/255),'location_mae_valid_only':float(np.mean(location)) if location else None,'background_max_error_valid_only':max(bg_errors) if bg_errors else None}
def read_prediction(root,record,public,arm,condition_mode):
    expected={'id','frames','frame_sha256','source_sha256','condition_sha256','arm'}
    if type(record)is not dict or set(record)!=expected:raise ValueError('prediction record keys differ')
    if record['id']!=public['id'] or record['arm']!=arm:raise ValueError('prediction identity/arm mismatch')
    if arm not in ['text','replace','concat'] or condition_mode not in ['correct','mirror']:raise ValueError('invalid evaluation configuration')
    if record['source_sha256']!=public['source_sha256']:raise ValueError('original source identity mismatch')
    key='source_sha256' if condition_mode=='correct' else 'mirror_sha256'
    if record['condition_sha256']!=public[key]:raise ValueError('actual model condition identity mismatch')
    paths=[f"clips/{public['id']}/frame-{f:03d}.png" for f in range(13)]
    if record['frames']!=paths:raise ValueError('prediction frame names/order differ')
    return read_frames(root,paths,record['frame_sha256'])
