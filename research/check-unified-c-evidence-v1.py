"""Verify saved C batch identities and preservation, without rerunning model probes."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/113-unified-multimodal'
PARENT='670427d69f586c62c23b6cfcd37e6cf29ae48731'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def verify(path,entry):
    path=Path(path)
    assert path.stat().st_size==entry['bytes'],path
    assert digest(path)==entry['sha256'],path


def previous(path):
    return subprocess.check_output(['git','show',PARENT+':'+path],cwd=ROOT)


def main():
    report_path=ROOT/'research/unified-c-evidence-v1.json'
    assert not report_path.exists()
    bindings=0
    release=read(LAB/'c-release-v1.json')
    for item in release['source_files']+release['asset_files']:
        verify(ROOT/item['cache_path'],item);bindings+=1
    for item in release['source_files']:
        verify(ROOT/'.references/multimodal-unified/janus-c-runtime-v1'/item['file'],item);bindings+=1
    for dirname in ['c-first-v1','c-runtime-v2']:
        report=read(LAB/'results'/dirname/'report.json');assert report['passed']
        for item in report['source_identities']:
            path=LAB/('results/c-plan-v1/manifest.json' if item['file']=='manifest.json' else item['file'])
            verify(path,item);bindings+=1
    old=(LAB/'c_runtime_v1.py').read_bytes();new=(LAB/'c_runtime_v2.py').read_bytes()
    assert new==old.replace(b'import argparse',b'import argparse\nimport hashlib',1)
    plan=LAB/'results/c-plan-v1';manifest=read(plan/'manifest.json')
    for file,key in [('requests.jsonl','requests_sha256'),('inputs.json','inputs_sha256')]:
        assert digest(plan/file)==manifest[key];bindings+=1
    for item in read(plan/'inputs.json').values():
        assert digest(plan/item['file'])==item['file_sha256'];bindings+=1
    jobs=[json.loads(line) for line in (plan/'requests.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(jobs)==1446 and all(j['status']=='not_started' and j['result'] is None for j in jobs)
    assert Counter(j['stage'] for j in jobs)=={'main':1440,'preflight':6}
    output_count=0
    for file in (LAB/'results/c-runtime-v2').glob('v2-*/records.jsonl'):
        for line in file.read_text(encoding='utf-8').splitlines():
            row=json.loads(line)
            for key,sha in [('image_file','image_file_sha256'),('raw_file','raw_sha256')]:
                if key in row:
                    assert digest(file.parent/row[key])==row[sha];output_count+=1
    full=read(ROOT/'research/unified-candidate-static-v14.json')
    assert full['passed'];verify(ROOT/full['candidate']['path'],full['candidate'])
    candidate=(ROOT/full['candidate']['path']).read_bytes()
    prior=previous(full['candidate']['path']);body=prior[prior.index(b'\n# ')+1:]
    assert len(body)==119106
    assert candidate[candidate.index(b'\n# ')+1:].startswith(body)
    marker='下方保留历史迁移记录。'.encode()
    handoff=(ROOT/'HANDOFF.md').read_bytes();suffix=handoff.split(marker,1)[1]
    assert len(suffix)==12558
    assert hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
    # Check local author-facing links, not external network resources.
    links=[]
    for md in [LAB/'README.md',LAB/'C_THIRD_PARTY_NOTICE.md',LAB/'C_EXPERIMENT_DESIGN_V1.md',LAB/'C_RUNTIME_ADDENDUM_V2.md']:
        for link in re.findall(r'\]\(([^)]+)\)',md.read_text(encoding='utf-8')):
            if '://' in link or link.startswith('#'):continue
            assert (md.parent/link.split('#')[0]).resolve().exists(),(md,link)
            links.append(link)
    changed=subprocess.check_output(['git','diff','--name-only',PARENT,'--','labs/113-unified-multimodal'],cwd=ROOT,text=True).splitlines()
    assert changed==['labs/113-unified-multimodal/README.md'],changed
    # All previous B/data implementation and receipts remain byte-identical to PARENT.
    r={'passed':True,'scope':'saved identities, local links and preserved baseline; no model rerun',
       'source_asset_report_plan_bindings_checked':bindings,'saved_output_SHA_checked':output_count,
       'local_links_checked':len(links),'prior_body_bytes_preserved':len(body),
       'historical_handoff_suffix_bytes':len(suffix),'B_and_data_tracked_files_unchanged':True,
       'v2_only_adds_hashlib_import':True,'planned_jobs_not_started':len(jobs),
       'actual_pretrained_model_jobs':0,'candidate':full['candidate']}
    report_path.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(r,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
