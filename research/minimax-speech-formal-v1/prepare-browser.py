from pathlib import Path
import json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;OLD=R/'research/minimax-music3-formal-v1'
def adapt(name):return (OLD/name).read_text(encoding='utf8').replace('__musicAudit','__speechAudit').replace('minimax-music3-formal/','minimax-speech-formal/').replace('4204','4205')
def put(name,s):p=D/name;assert not p.exists();p.write_text(s,encoding='utf8')
put('browser-start.js',adapt('browser-start.js'))
s=adapt('browser-article.js').replace("kind==='model'?2:1","3").replace('[data-music-hierarchy]','[data-reference-prefix]').replace('[data-music-window]','[data-affine-density]');put('browser-article.js',s)
s=adapt('browser-reading.js').replace('model-minimax-music3','model-minimax-speech').replace('先决定下一帧','声音相像');put('browser-reading.js',s)
s=adapt('browser-search.js').replace('MiniMax Music3','MiniMax Speech').replace('/models/minimax-music3','/models/minimax-speech').replace('Lab142','Lab143').replace('/labs/music-hierarchy','/labs/reference-voice').replace('长歌分块以后','两种flow').replace('overlap-crops','density-change');put('browser-search.js',s)
s=adapt('browser-download.js').replace('Lab142','Lab143').replace('download-music-hierarchy-v1.zip','download-reference-voice-v1.zip');put('browser-download.js',s)
expected=re.findall(r'```bash\n(.*?)\n```',(R/'labs/143-reference-voice/README.md').read_text(encoding='utf8'),re.S);assert len(expected)==5;s=adapt('browser-code.js');a=s.index(' const expected=');b=s.index('\n const blocks=',a);s=s[:a]+' const expected='+json.dumps(expected,ensure_ascii=False)+';'+s[b:];put('browser-code.js',s)
s=adapt('check-http.py').replace('minimax-music3','minimax-speech').replace('music-hierarchy','reference-voice');a=s.index('for p,target in [');b=s.index(']:\n    url=',a);s=s[:a]+"for p,target in [('models/','models/minimax-speech'),('labs/','labs/reference-voice'),('models/minimax-music3','models/minimax-speech'),('course/16-multimodal/audio-inputs','models/minimax-speech'),('course/16-multimodal/speech-generation-dialogue','labs/reference-voice'),('course/16-multimodal/flow-matching','labs/reference-voice')]"+s[b+1:];put('check-http.py',s)
print({'prepared':7,'bash_blocks':len(expected)})
