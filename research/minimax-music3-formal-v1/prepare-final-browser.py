from pathlib import Path
D=Path(__file__).resolve().parent
s=(D/'browser-final.js').read_text(encoding='utf8')
old="const unexpected=a.failedRequests.filter(x=>x.url!==a.download.url||x.failure?.errorText!=='net::ERR_ABORTED');if(unexpected.length)throw new Error(JSON.stringify(unexpected));"
new="""const d=a.audioDiagnostic;if(!d?.passed||d.state.error||d.state.readyState!==4||d.state.duration!==10.666625||d.failures.length!==2||d.failures.some(x=>x.phase!=='load-metadata'||x.failure?.errorText!=='net::ERR_ABORTED')||d.responses.length!==2||d.responses.some(x=>x.status!==206))throw new Error('audio diagnostic evidence');
 const mediaUrl=a.audio.before.src,mediaAborts=a.failedRequests.filter(x=>x.url===mediaUrl&&x.failure?.errorText==='net::ERR_ABORTED');if(mediaAborts.length!==4)throw new Error('unexpected media cancellation count');
 const unexpected=a.failedRequests.filter(x=>!(x.failure?.errorText==='net::ERR_ABORTED'&&(x.url===a.download.url||x.url===mediaUrl)));if(unexpected.length)throw new Error(JSON.stringify(unexpected));"""
assert s.count(old)==1;s=s.replace(old,new).replace('audio:a.audio,','audio:a.audio,audio_diagnostic:d,expected_media_cancellations:mediaAborts.length,')
p=D/'browser-final-v2.js';assert not p.exists();p.write_text(s,encoding='utf8')
