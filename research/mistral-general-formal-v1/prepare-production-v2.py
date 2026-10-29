from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parents[1]
def put(name,text):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:f.write(text)
for name in ['start-preview','close-preview']:
 s=(D/(name+'.ps1')).read_text('utf8').replace('build-v1','build-v2').replace('preview-v1','preview-v2').replace('process-v1','process-v2').replace('closure-v1','closure-v2')
 if name=='start-preview':s=s.replace('$readyAttempt -lt 12','$readyAttempt -lt 30')
 put(name+'-v2.ps1',s)
names=[f'browser-layout-{i}' for i in range(4)]+['browser-numeric','browser-reader','browser-details']
for name in names:put(name+'-v2.js',(D/(name+'.js')).read_text('utf8').replace('/production-v1/','/production-v2/'))
put('browser-visual-final.js',(D/'browser-visual-v2.js').read_text('utf8').replace('/production-v1/visual-stable/','/production-v2/visual/'))
for name in ['layout-final','visual','numeric','details']:(R/'output/playwright/mistral-general-formal-v1/production-v2'/name).mkdir(parents=True)
print('Prepared isolated final screenshot paths and second-build preview records; no production source changes.')
