from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parents[1]
def put(name,text):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:f.write(text)
for name in ['start-preview','close-preview']:
 s=(D/(name+'-v2.ps1')).read_text('utf8').replace('build-v2','build-v3').replace('preview-v2','preview-v3').replace('process-v2','process-v3').replace('closure-v2','closure-v3')
 put(name+'-v3.ps1',s)
names=[f'browser-layout-{i}' for i in range(4)]+['browser-numeric','browser-reader','browser-details']
for name in names:put(name+'-v3.js',(D/(name+'-v2.js')).read_text('utf8').replace('/production-v2/','/production-v3/'))
put('browser-visual-v3.js',(D/'browser-visual-final.js').read_text('utf8').replace('/production-v2/','/production-v3/'))
download=(D/'check-download-v2.py').read_text('utf8')
download=download.replace("label=sys.argv[1];assert label in ['v1-corrected','v2']", "label=sys.argv[1];assert label=='v3'")
download=download.replace("production='production-v1' if label=='v1-corrected' else 'production-v2'", "production='production-v3'")
put('check-download-v3.py',download)
for name in ['layout-final','visual','numeric','details']:(R/'output/playwright/mistral-general-formal-v1/production-v3'/name).mkdir(parents=True)
print('Prepared third-build verification without overwriting prior evidence.')
