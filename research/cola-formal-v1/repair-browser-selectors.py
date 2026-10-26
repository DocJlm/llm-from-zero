from pathlib import Path
import json,shutil
D=Path(__file__).resolve().parent;p=D/'browser-interactions.js'
assert not (D/'browser-interactions-source-v2.js').exists()
shutil.copyfile(p,D/'browser-interactions-source-v2.js')
text=p.read_text('utf-8')
text=text.replace("getByLabel('编码器q怎样选卡',{exact:true})","getByRole('combobox',{name:'编码器q怎样选卡',exact:true})")
text=text.replace("getByLabel(name,{exact:true})","getByRole('combobox',{name,exact:true})")
text=text.replace("getByLabel('每latent的token数',{exact:true})","getByRole('combobox',{name:'每latent的token数',exact:true})")
p.write_text(text,encoding='utf-8',newline='\n')
with (D/'browser-selector-repair.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({
 'failure':'getByLabel exact included nested option text, so selector did not resolve; the accessible combobox name is correct',
 'evidence':'browser-select-labels-v1.json',
 'repair':'use observed combobox accessible names; preserve v2 harness source and timeout log',
 'secondary_shell_attempt':'PowerShell parsing failed before execution; repaired via standalone Python script',
 'product_change':False},f,ensure_ascii=False,indent=2);f.write('\n')
print('Selectors use observed accessible combobox names.')
