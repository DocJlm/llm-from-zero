from pathlib import Path
import urllib.request,urllib.parse,hashlib,json,concurrent.futures,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-code-v1'
def save(name,obj):
    with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def fetch(item):
    key,path,repo,sha=item;dest=C/key/path;assert not dest.exists(),dest
    url=f'https://raw.githubusercontent.com/{repo}/{sha}/{path}'
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897','http':'http://127.0.0.1:7897'}))
    try:
        with opener.open(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-source-reading/1.0','Accept-Encoding':'identity'}),timeout=90) as res:
            data=res.read(4*1024*1024+1);status=res.status
        assert len(data)<=4*1024*1024
        content=data.decode('utf8');tree=ast.parse(content)
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        definitions=[]
        for node in tree.body:
            if isinstance(node,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)):
                definitions.append({'name':node.name,'type':type(node).__name__,'lines':[node.lineno,node.end_lineno]})
                if isinstance(node,ast.ClassDef):
                    for child in node.body:
                        if isinstance(child,(ast.FunctionDef,ast.AsyncFunctionDef)):definitions.append({'name':node.name+'.'+child.name,'type':'method','lines':[child.lineno,child.end_lineno]})
        return {'path':dest.relative_to(R).as_posix(),'repository':repo,'revision':sha,'repository_path':path,'url':url,'status':status,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'lines':len(content.splitlines()),'definitions':definitions,'reading':'downloaded_and_AST_indexed_not_read','executed':False}
    except Exception as e:return {'path':dest.relative_to(R).as_posix(),'url':url,'error':str(e),'reading':'fetch_failed'}
if __name__=='__main__':
    identities=json.loads((R/'research/hunyuan-image-primary-v1/acquisition-intake.json').read_bytes())['identities']
    paths={
    'dit':['sample_t2i.py','hydit/config.py','hydit/constants.py','hydit/inference.py','hydit/modules/models.py','hydit/modules/attn_layers.py','hydit/modules/posemb_layers.py','hydit/modules/text_encoder.py','hydit/modules/embedders.py','hydit/diffusion/pipeline.py','hydit/diffusion/gaussian_diffusion.py'],
    'image21':['hyimage/diffusion/pipelines/hunyuanimage_pipeline.py','hyimage/diffusion/pipelines/hunyuanimage_refiner_pipeline.py','hyimage/diffusion/cfg_utils.py','hyimage/models/hunyuan/configs/hunyuanimage_config.py','hyimage/models/hunyuan/modules/hunyuanimage_dit.py','hyimage/models/hunyuan/modules/models.py','hyimage/models/hunyuan/modules/posemb_layers.py','hyimage/models/hunyuan/modules/token_refiner.py','hyimage/models/text_encoder/__init__.py','hyimage/models/text_encoder/byT5/__init__.py','hyimage/models/vae/__init__.py'],
    'image30':['hunyuan_image_3/modeling_hunyuan_image_3.py','hunyuan_image_3/hunyuan_image_3_pipeline.py','hunyuan_image_3/cache_utils.py','hunyuan_image_3/image_processor.py','hunyuan_image_3/tokenization_hunyuan_image_3.py','hunyuan_image_3/configuration_hunyuan_image_3.py','run_image_gen.py']}
    tasks=[(key,path,identities[key]['repo'],identities[key]['sha']) for key,items in paths.items() for path in items]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,tasks))
    save('acquisition-v1.json',{'identities':identities,'sources':rows,'weights':0,'runtime_execution':False})
    assert all('error' not in x for x in rows)
    print(json.dumps({'files':len(rows),'bytes':sum(x['bytes'] for x in rows),'lines':sum(x['lines'] for x in rows),'state':'downloaded_and_AST_indexed_not_read'},ensure_ascii=False))
