"""Preserve v1, apply root's course-location correction, and freeze/verify v2.
No arithmetic rerun. The original two text files remain byte-verifiable.
"""
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import argparse, importlib.util, json

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'research/reading/dapo-primary-freeze.json'
NEW=ROOT/'research/reading/dapo-primary-freeze-v2.json'
MAPPING={f'research/reading/dapo-primary-{name}.md':f'research/reading/dapo-primary-before-location-fix/dapo-primary-{name}.md' for name in ['notes','handoff']}

def identity(p):
    raw=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':sha256(raw).hexdigest()}

def check_rows(rows,mapping=None):
    for row in rows:
        path=ROOT/(mapping or {}).get(row['path'],row['path'])
        actual=identity(path);actual['path']=row['path']
        assert actual==row,row['path']

def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['create','verify']);arg=parser.parse_args()
    old=json.loads(OLD.read_text(encoding='utf-8'))
    if arg.action=='create':
        if NEW.exists():raise FileExistsError(NEW)
        check_rows(old['products']+old['upstream_and_derived_sources'])
        for current,backup in MAPPING.items():
            p=ROOT/backup;p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:f.write((ROOT/current).read_bytes())
        notes=ROOT/'research/reading/dapo-primary-notes.md'
        s=notes.read_bytes().decode('utf-8')
        for a,b in [('供 1107 与带读选用','供 1106（GRPO 与变体）及带读选用，验证器问题与 1107 关联'),
                    ('## 10. 给 1107 / 后续带读的可用组织与边界','## 10. 给 1106 / 后续带读的可用组织与边界')]:
            assert s.count(a)==1;s=s.replace(a,b)
        notes.write_bytes(s.encode('utf-8'))
        handoff=ROOT/'research/reading/dapo-primary-handoff.md'
        s=handoff.read_bytes().decode('utf-8')
        changes=[('待主代理选择用于1107/带读','待主代理选择用于1106（GRPO与变体）/带读；验证器与奖励投机部分关联1107'),
                 ('`research/dapo-primary-freeze.py` / `research/reading/dapo-primary-freeze.json`：本批产物与上游字节清单、可复核检查入口。','`research/dapo-primary-freeze-v2.py` / `research/reading/dapo-primary-freeze-v2.json`：最终批产物与上游字节清单、可复核检查入口。v1 freeze和定位修正前两份文字保留，v2验证同时映射核验旧身份。'),
                 ('research/dapo-primary-freeze.py verify','research/dapo-primary-freeze-v2.py verify')]
        for a,b in changes:assert s.count(a)==1;s=s.replace(a,b)
        s+='\n定位修正时序：v1冻结刚完成后收到root组织修正，DAPO四项技巧归1106，1107为验证器/奖励投机。仅笔记开头/末节与本交接入口文字调整；两份旧文件逐字节存入`dapo-primary-before-location-fix/`。算术设计、检查器、结果、来源及阅读台账未变，未重跑算术。v2冻结明确映射核原v1的17产物和103来源。\n'
        handoff.write_bytes(s.encode('utf-8'))
    check_rows(old['products']+old['upstream_and_derived_sources'],MAPPING)
    spec=importlib.util.spec_from_file_location('dapo_own_v1_validator',ROOT/'research/dapo-primary-freeze.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    summary=module.semantic_checks()
    if arg.action=='create':
        products=[]
        for directory in ['research','research/manifests','research/reading']:
            products.extend(p for p in (ROOT/directory).glob('dapo-primary-*') if p.is_file() and p!=NEW)
        products.extend(ROOT/p for p in MAPPING.values())
        data={'schema':'dapo-primary-research-freeze-v2','utc':datetime.now(timezone.utc).isoformat(),
              'change':'Course placement only: 1106 methods, associated verifier discussion 1107. No math/source/result changes or rerun.',
              'historical_freeze':identity(OLD),'historical_path_mapping':MAPPING,'reading_and_check_summary':summary,
              'products':[identity(p) for p in sorted(set(products))],
              'upstream_and_derived_sources':old['upstream_and_derived_sources']}
        with NEW.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
    data=json.loads(NEW.read_text(encoding='utf-8'));check_rows(data['products']+data['upstream_and_derived_sources'])
    print(json.dumps({'status':'verified','freeze':NEW.relative_to(ROOT).as_posix(),'sha256':sha256(NEW.read_bytes()).hexdigest(),
                      'products':len(data['products']),'sources':len(data['upstream_and_derived_sources']),
                      'historical_products_verified':len(old['products']),'historical_sources_verified':len(old['upstream_and_derived_sources']),**summary},ensure_ascii=False))

if __name__=='__main__':main()
