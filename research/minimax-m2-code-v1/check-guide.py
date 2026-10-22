from pathlib import Path
import ast,contextlib,hashlib,io,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references/minimax-m2-primary-v1';C=R/'.references/minimax-m2-code-v1'
def blocks(path):return list(re.finditer(r'```python\r?\n([\s\S]*?)```',path.read_text(encoding='utf8')))
rows=[];parser_code=None
for relative in ['github/docs/tool_calling_guide.md','github/docs/mlx_deploy_guide.md','hf/docs/transformers_deploy_guide.md']:
 p=S/relative;text=p.read_text(encoding='utf8')
 for i,block in enumerate(blocks(p),1):
  code=block[1];start=text[:block.start(1)].count('\n')+1;row={'path':p.relative_to(R).as_posix(),'block':i,'source_start_line':start}
  try:ast.parse(code);row['AST']='pass'
  except SyntaxError as e:row.update(AST='fail',source_error_line=start+e.lineno-1,message=e.msg,source_text=e.text)
  rows.append(row)
  if relative.endswith('tool_calling_guide.md') and 'def parse_tool_calls(' in code:parser_code=code
assert parser_code is not None;tree=ast.parse(parser_code);assert {n.name for n in tree.body if isinstance(n,ast.FunctionDef)}=={'extract_name','convert_param_value','parse_tool_calls'}
assert all(isinstance(n,(ast.Import,ast.ImportFrom,ast.FunctionDef)) for n in tree.body)
(C/'guide-parser.py').write_text(parser_code,encoding='utf8');namespace={};exec(compile(parser_code,str(C/'guide-parser.py'),'exec'),namespace);parse=namespace['parse_tool_calls'];cases=[]
schema={'name':'lookup','parameters':{'type':'object','properties':{'n':{'type':'integer'},'flag':{'type':'boolean'},'text':{'type':'string'},'items':{'type':'array'}},'required':['n']}}
def raw(parameters,name='lookup'):return '<minimax:tool_call><invoke name="'+name+'">'+parameters+'</invoke></minimax:tool_call>'
def param(name,value):return '<parameter name="'+name+'">'+value+'</parameter>'
def run(name,text,tools,expected):
 out=io.StringIO()
 with contextlib.redirect_stdout(out):actual=parse(text,tools)
 assert actual==expected,(name,actual,expected);cases.append({'name':name,'synthetic_text':text,'returned':actual,'stdout':out.getvalue(),'no_tool_executed':True})
run('valid-flat',raw(param('n','2')),[schema],[{'name':'lookup','arguments':{'n':2}}])
run('valid-wrapped',raw(param('n','2')),[{'type':'function','function':schema}],[{'name':'lookup','arguments':{'n':2}}])
run('boolean-invalid-coerced',raw(param('flag','maybe')),[schema],[{'name':'lookup','arguments':{'flag':False}}])
run('integer-invalid-kept-string',raw(param('n','two')),[schema],[{'name':'lookup','arguments':{'n':'two'}}])
run('string-null-becomes-none',raw(param('text','null')),[schema],[{'name':'lookup','arguments':{'text':None}}])
run('invalid-array-kept-string',raw(param('items','[bad]')),[schema],[{'name':'lookup','arguments':{'items':'[bad]'}}])
run('missing-required-accepted',raw(''),[schema],[{'name':'lookup','arguments':{}}])
run('unknown-tool-accepted',raw(param('x','abc'),'unlisted'),[schema],[{'name':'unlisted','arguments':{'x':'abc'}}])
run('unknown-parameter-accepted',raw(param('extra','abc')),[schema],[{'name':'lookup','arguments':{'extra':'abc'}}])
run('duplicate-last-wins',raw(param('n','1')+param('n','2')),[schema],[{'name':'lookup','arguments':{'n':2}}])
run('missing-end-empty',raw(param('n','1')).removesuffix('</minimax:tool_call>'),[schema],[])
run('inside-think-still-parsed','<think>'+raw(param('n','3'))+'</think>EXPLANATION',[schema],[{'name':'lookup','arguments':{'n':3}}])
number={'name':'lookup','parameters':{'properties':{'n':{'type':'number'}}}}
run('nonfinite-overflow-empties-whole-batch',raw(param('n','1'))+raw(param('n','Infinity')),[number],[])
run('empty-output','plain answer',[schema],[])
mapping=[]
for en,cn in [('github/docs/tool_calling_guide.md','github/docs/tool_calling_guide_cn.md'),('github/docs/sglang_deploy_guide.md','github/docs/sglang_deploy_guide_cn.md'),('github/docs/vllm_deploy_guide.md','github/docs/vllm_deploy_guide_cn.md'),('hf/docs/transformers_deploy_guide.md','hf/docs/transformers_deploy_guide_cn.md')]:
 a=(S/en).read_text(encoding='utf8');b=(S/cn).read_text(encoding='utf8');aa=re.findall(r'```([^\n]*)\n([\s\S]*?)```',a);bb=re.findall(r'```([^\n]*)\n([\s\S]*?)```',b);mapping.append({'en':en,'cn':cn,'en_blocks':len(aa),'cn_blocks':len(bb),'exact_fenced_blocks_equal':aa==bb,'translation_prose_read':False})
report={'passed':True,'AST_blocks':rows,'AST_pass':sum(r['AST']=='pass' for r in rows),'AST_fail':sum(r['AST']=='fail' for r in rows),'upstream_parser_cases':cases,'case_count':len(cases),'executed_scope':'Only reviewed three pure parsing functions and stdlib imports;no HTTP client/example/tool execution.','parser_sha256':hashlib.sha256((C/'guide-parser.py').read_bytes()).hexdigest(),'translation_mapping':mapping}
(D/'guide-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k not in ['upstream_parser_cases','translation_mapping']}))
