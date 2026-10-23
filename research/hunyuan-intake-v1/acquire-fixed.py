from pathlib import Path
import json,concurrent.futures
from acquire import fetch,R,D,C
def main():
 head=json.loads((C/'large/github-head.json').read_bytes())['sha']
 targets=[('large/tree.json',f'https://api.github.com/repos/Tencent-Hunyuan/Tencent-Hunyuan-Large/git/trees/{head}?recursive=1')]+[(f'large/repo/{name}',f'https://raw.githubusercontent.com/Tencent-Hunyuan/Tencent-Hunyuan-Large/{head}/{name}') for name in ['README.md','README_CN.md','LICENSE.txt','Notice','.gitmodules','requirements.txt']]
 selected=['Hunyuan-A13B','Hunyuan-7B','Tencent-Hunyuan-7B-0124','Hunyuan-TurboS','Hunyuan-TurboS3','Hy3-preview','Hy3','Hy4-preview','HunyuanVision','HunyuanOCR','HunyuanImage-3.0','HunyuanVideo-1.5','AuK','Hy-MT2']
 organization={x['name']:x for x in json.loads((C/'organization.json').read_bytes())}
 for name in selected:
  repo=organization[name];targets.append((f'heads/{name}.json',f"https://api.github.com/repos/{repo['full_name']}/commits/{repo['default_branch']}"))
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
 p=R/'research/manifests/hunyuan-intake-v1.json';meta=json.loads(p.read_bytes());meta['large_github_commit']=head;meta['sources'].extend(rows);p.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 for row in rows:print(json.dumps({k:row[k] for k in ['path','status','bytes','error'] if k in row},ensure_ascii=False))
 tree=json.loads((C/'large/tree.json').read_bytes());assert not tree['truncated']
 print('TREE',json.dumps([r['path'] for r in tree['tree'] if r['type']=='blob'],ensure_ascii=False))
if __name__=='__main__':main()
