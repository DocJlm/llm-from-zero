from pathlib import Path
import json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;OLD=R/'research/minimax-h3-formal-v1'
def adapt(name):
    return (OLD/name).read_text(encoding='utf8').replace('__h3Audit','__musicAudit').replace('minimax-h3-formal/','minimax-music3-formal/').replace('4203','4204')
def put(name,s):
    p=D/name;assert not p.exists();p.write_text(s,encoding='utf8')
put('browser-start.js',adapt('browser-start.js'))
s=adapt('browser-article.js').replace('[data-av-reference]','[data-music-hierarchy]').replace('[data-av-clock]','[data-music-window]')
put('browser-article.js',s)
s=adapt('browser-reading.js').replace('model-minimax-h3','model-minimax-music3').replace('画面和声音','先决定下一帧')
put('browser-reading.js',s)
s=adapt('browser-search-v2.js').replace('MiniMax H3','MiniMax Music3').replace('/models/minimax-h3','/models/minimax-music3').replace('Lab141','Lab142').replace('/labs/av-layout','/labs/music-hierarchy').replace('十秒视频为什么','长歌分块以后').replace('十秒视频','长歌分块以后').replace('frame-alignment','overlap-crops')
put('browser-search.js',s)
s=adapt('browser-download.js').replace('Lab141','Lab142').replace('download-av-layout-v1.zip','download-music-hierarchy-v1.zip')
put('browser-download.js',s)
expected=re.findall(r'```bash\n(.*?)\n```',(R/'labs/142-music-hierarchy/README.md').read_text(encoding='utf8'),re.S);assert len(expected)==5
s=adapt('browser-code.js');a=s.index(' const expected=');b=s.index('\n const blocks=',a);s=s[:a]+' const expected='+json.dumps(expected,ensure_ascii=False)+';'+s[b:]
s=s.replace('count()!==4','count()!==5').replace('i<4','i<5')
a=s.index('  const table=');b=s.index("  if(await page.evaluate",a);s=s[:a]+s[b:]
put('browser-code.js',s)
s=adapt('check-http.py').replace('minimax-h3','minimax-music3').replace('av-layout','music-hierarchy')
a=s.index('for p,target in [');b=s.index(']:\n    url=',a)
s=s[:a]+"for p,target in [('models/','models/minimax-music3'),('labs/','labs/music-hierarchy'),('models/minimax-h3','models/minimax-music3'),('course/16-multimodal/audio-inputs','models/minimax-music3'),('course/16-multimodal/flow-matching','labs/music-hierarchy')]"+s[b+1:]
put('check-http.py',s)
print(json.dumps({'prepared':9,'command_blocks':len(expected)}))
