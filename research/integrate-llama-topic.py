"""Copy the eight checked drafts without changing their archived author versions."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
DRAFT=ROOT/'research/reading/llama-drafts'
MAPPING={
    'models/llama-history.md':'models/llama-history.md',
    'models/llama-4.md':'models/llama-4.md',
    'papers/llama-1.md':'papers/llama-1.md',
    'papers/llama-2.md':'papers/llama-2.md',
    'papers/code-llama.md':'papers/code-llama.md',
    'papers/llama-3.md':'papers/llama-3.md',
    'llama-supervision.md':'labs/llama-supervision.md',
    'llama-routing.md':'labs/llama-routing.md',
}
def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()

def main():
    checked=[]
    checked.extend(json.loads((ROOT/'research/reading/llama-history-static-v2.json').read_text(encoding='utf-8'))['rows'])
    for version in ['llama-resume-drafts-validation-v3','llama-final-validation-v3']:
        checked.extend(json.loads((ROOT/f'research/reading/{version}/validation.json').read_text(encoding='utf-8'))['markdown_render']['results'])
    identities={row['file'].replace('\\','/'):row['sha256'] for row in checked}
    for source,target in MAPPING.items():
        file=DRAFT/source
        assert identities[file.relative_to(ROOT).as_posix()]==digest(file), source
        assert not (ROOT/'docs/zh-cn'/target).exists(),target
    rows=[]
    titles={
        'papers/llama-2.md': ('Llama 2: Open Foundation and Fine-Tuned Chat Models','https://arxiv.org/pdf/2307.09288v2'),
        'papers/code-llama.md': ('Code Llama: Open Foundation Models for Code','https://arxiv.org/pdf/2308.12950v3'),
        'papers/llama-3.md': ('The Llama 3 Herd of Models','https://arxiv.org/pdf/2407.21783v3'),
    }
    for source,target in MAPPING.items():
        original=DRAFT/source
        raw=original.read_text(encoding='utf-8')
        if target in titles:
            title,url=titles[target]
            raw=raw.replace('kind: paper\n',f'kind: paper\noriginalTitle: "{title}"\noriginalUrl: {url}\n',1)
        lines=raw.splitlines()
        group='Llama架构与训练演进' if target.startswith('models/') else 'Llama模型报告' if target.startswith('papers/') else None
        if group:
            lines=[f'part: {group}' if line.startswith('part: ') else line for line in lines]
        raw='\n'.join(lines)+'\n'
        if target=='models/llama-4.md':
            raw=raw.replace('kind: model\n','kind: model\nfamily: Meta Llama\nversions:\n  - Llama 4 Scout\n  - Llama 4 Maverick\n',1)
            raw=raw.replace('资料截止日期是2024年8月','训练资料截止日期是2024年8月')
        if target=='papers/llama-3.md':
            raw=raw.replace('报告默认SFT设置包括学习率','报告为其中最大的模型给出的SFT设置包括学习率')
        file=ROOT/'docs/zh-cn'/target
        file.parent.mkdir(parents=True,exist_ok=True)
        with file.open('x',encoding='utf-8',newline='\n') as stream: stream.write(raw)
        rows.append({'source':original.relative_to(ROOT).as_posix(),'source_sha256':digest(original),
                     'target':file.relative_to(ROOT).as_posix(),'initial_target_sha256':digest(file)})
    report={'scope':'Author-checked drafts copied to formal pages; paper/family metadata and grouping completed. No website acceptance yet.', 'rows':rows}
    with (ROOT/'research/reading/llama-topic-integration-sources.json').open('x',encoding='utf-8') as stream:
        json.dump(report,stream,ensure_ascii=False,indent=2)
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
