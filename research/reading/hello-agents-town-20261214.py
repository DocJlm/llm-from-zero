"""Static scene checks and a deliberately small model of late responses."""
from collections import Counter
import re
import xml.etree.ElementTree as ET

import hello_agents_sources as refs
import systems_av_evidence as av
import systems_media_evidence as media
import systems_detached_media as cache
from systems_mixed_batch import MixedBatch

PRIOR = '60a5f7eb6652d36fad8d38d5b828c32d0cacb7856239b067f55367274f7ba3c6'
ROOT = 'code/chapter15/Helloagents-AI-Town/helloagents-ai-town/'


def files(corpus):
    content,extra = {},[]
    for (repo,path),r in corpus.documents.items():
        if repo!=refs.REPO or not path.startswith(ROOT):
            continue
        rel = path[len(ROOT):]
        if rel.endswith(('.uid','.import','.tscn')):
            raw = media.verified(r)
            extra.append(dict(path=rel,blob=r['blob_sha'],sha256=media.digest(raw)))
        elif rel.endswith(('.gd','.godot')):
            raw = corpus.document(repo,path)
        else:
            continue
        content[rel] = raw.decode('utf-8-sig')
    assert len(extra)==24
    return content,extra


def scenes(corpus,source):
    identifiers = {}
    for i in range(2347,2361):
        path = corpus.media[i]['path'].removeprefix(ROOT)
        info = source[path+'.import']
        assert f'source_file="res://{path}"' in info
        identifiers[path] = re.search('uid="([^"]+)"',info)[1]
        if i<2350:
            assert 'loop=false' in info
    for name,text in source.items():
        if name.endswith('.uid'):
            identifiers[name[:-4]] = text.strip()
        if name.endswith('.tscn'):
            identifiers[name] = re.search('uid="([^"]+)"',text)[1]
    assert 'config/icon="res://icon.svg"' in source['project.godot']
    start = re.search('run/main_scene="([^"]+)"',source['project.godot'])[1]
    nominal = identifiers['scenes/main.tscn']
    assert start=='uid://b21hnf84ctx7e' and nominal=='uid://vd6f817st20r'
    assert start not in identifiers.values()
    links,shapes = [],{}
    for scene in ['main','player','npc','dialogue_ui']:
        raw = source[f'scenes/{scene}.tscn']
        targets = {}
        for uid,path,rid in re.findall(r'^\[ext_resource type="[^"]+" uid="([^"]+)" path="res://([^"]+)" id="([^"]+)"\]',raw,re.M):
            original, = [q for q in identifiers if q.casefold()==path.casefold()]
            targets[rid] = original
            links.append(dict(scene=scene,path=path,actual=original,uid_match=identifiers[original]==uid))
        assert len(targets)==raw.count('[ext_resource ')
        assert set(re.findall(r'ExtResource\("([^"]+)"\)',raw))==set(targets)
        boxes = re.findall(r'atlas = ExtResource\("([^"]+)"\)\nregion = Rect2\((\d+), (\d+), (\d+), (\d+)\)',raw)
        assert len(boxes)==raw.count('region = Rect2')
        for rid,*rect in boxes:
            x,y,w,h = map(int,rect)
            path = ROOT+targets[rid]
            i, = [i for i in range(2350,2354) if corpus.media[i]['path']==path]
            width,height = media.picture(media.verified(corpus.media[i]))['size']
            assert w>0 and h>0 and x+w<=width and y+h<=height
        shapes[scene] = dict(count=len(boxes),heights=dict(sorted(Counter(x[-1] for x in boxes).items())))
    assert sum(x['count'] for x in shapes.values())==120 and len(links)==16
    mismatches = {x['path'] for x in links if x['path']!=x['actual']}
    assert mismatches=={x['path'] for x in links if not x['uid_match']}
    assert mismatches=={'assets/Audio/Running.mp3','assets/Audio/interact.mp3'}
    assert 'autoplay = true' in source['scenes/main.tscn']
    player = source['scripts/player.gd']
    assert 'if not is_playing_running_sound:' in player and 'running_sound.play()' in player
    assert 'interact_sound.play()' in player
    return dict(links=links,regions=shapes,start_uid=start,main_uid=nominal)


def routing(source):
    ui = source['scripts/dialogue_ui.gd']
    client = source['scripts/api_client.gd']
    assert 'chat_response_received.emit(npc_name, msg)' in client and 'chat_error.emit("对话失败")' in client
    assert 'if npc_name != current_npc_name:' in ui and 'func _on_chat_error(error_message: String)' in ui
    assert 'current_npc_name = ""' in ui and 'current_npc_name = npc_name' in ui
    # Only the write decision in the two callbacks, not Godot or real HTTP events.
    # Each test starts after sending (A, session 1, request 1).
    event = ('A',1,1)
    results = []
    for name,active,consumed in [('same',event,False),('closed',None,False),
                                 ('other',('B',2,2),False),('reopen',('A',2,2),False),
                                 ('newer',('A',1,2),False),('replay',event,True)]:
        for ok in [True,False]:
            write = not ok or (active is not None and event[0]==active[0])
            pending = set() if consumed or active is None else {active}
            accepted = event==active and event in pending
            if accepted:
                pending.remove(event)
            assert accepted==(name=='same') and event not in pending
            results.append(dict(case=name,success=ok,original_write=write,one_pending=accepted))
    assert sum(r['original_write'] for r in results)==10
    return results


def inspect(c,i,raw):
    if i==2360:
        svg = ET.fromstring(raw)
        assert svg.get('width')==svg.get('height')=='128'
        return dict(tags=dict(Counter(n.tag.split('}')[-1] for n in svg.iter())))
    clip = av.inspect_av(c.media[i])
    assert clip['audio']['samples']=={2347:945231,2348:32779,2349:13372}[i]
    return dict(clip=clip,listened=False)


def main():
    b = MixedBatch(__file__,'llm-cookbook-cs229-20261214',PRIOR,[*range(2350,2360),2361,*range(2569,2573)],
                   [2347,2348,2349,2360],'extra',refs.REPO)
    assert 'by-nc-sa/4.0/' in b.document(r'README\.md')
    data,extra = files(b.corpus)
    evidence = dict(resources=scenes(b.corpus,data),static_files=extra,simulation=routing(data),
                    helpers={m.__name__:refs.provenance(m) for m in [av,refs,cache]})
    b.finish_mixed(lambda i,raw:inspect(b.corpus,i,raw),evidence,expected_unique=19)


if __name__=='__main__':
    with cache.detached(),refs.linked():
        main()
