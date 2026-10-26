from pathlib import Path
import json,shutil
D=Path(__file__).resolve().parent;p=D/'browser-interactions.js'
shutil.copyfile(p,D/'browser-interactions-source-v1.js')
text=p.read_text('utf-8');begin=text.index('for(const c of ')+len('for(const c of ')
cases,length=json.JSONDecoder().raw_decode(text[begin:])
for case in cases:case['result']['total_events']=len(case['result'].pop('events'))
text=text[:begin]+json.dumps(cases,ensure_ascii=False,separators=(',',':'))+text[begin+length:]
text=text.replace('c.result.events.length','c.result.total_events')
p.write_text(text,encoding='utf-8',newline='\n')
with (D/'browser-command-repair.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({
 'failure':'Windows CreateProcess WinError206 before browser command started; embedded full event fixtures exceeded command-line limit',
 'repair':'preserved original source; retain counts and raw/returned block tokens for eleven cases, omit unused event arrays from CLI payload',
 'characters_after':len(text),'cases':len(cases),'browser_actions_on_failed_attempt':0},f,ensure_ascii=False,indent=2);f.write('\n')
print('Compact browser script characters:',len(text))
