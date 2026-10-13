"""Pin early official LAVIS sources; a tree listing is not source reading."""
from pathlib import Path
from datetime import datetime, timezone
import importlib.util
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-blip2/code-intake-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-blip2-code-intake-v1.json'


def main():
    if MANIFEST.exists():
        raise RuntimeError('preserve existing manifest')
    spec = importlib.util.spec_from_file_location('acquire', ROOT / 'research/acquire-clip-primary-v1.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    raw, commit_record = helper.fetch(
        'https://api.github.com/repos/salesforce/LAVIS/commits?until=2023-02-01T00%3A00%3A00Z&per_page=1',
        OUT / 'historical-commit.json')
    commits = json.loads(raw)
    assert isinstance(commits, list) and commits
    commit = commits[0]['sha']
    raw, tree_record = helper.fetch(
        f'https://api.github.com/repos/salesforce/LAVIS/git/trees/{commit}?recursive=1', OUT / 'tree.json')
    tree = json.loads(raw)
    assert not tree['truncated']
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                  status='historical_commit_and_tree_acquired_no_source_read', commit=commit,
                  commit_date=commits[0]['commit']['committer']['date'],
                  commit_message=commits[0]['commit']['message'],
                  selection='Last official LAVIS commit before 2023-02-01T00:00:00Z, early BLIP2 public release; not exact ICML training provenance',
                  records=[commit_record, tree_record],
                  file_count=sum(item['type'] == 'blob' for item in tree['tree']),
                  source_files_read=0, upstream_code_executed=False, weights_downloaded=False)
    helper.save(MANIFEST, (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(result, ensure_ascii=False))
    print(json.dumps([dict(path=item['path'], bytes=item.get('size')) for item in tree['tree']
                      if item['type'] == 'blob' and ('blip2' in item['path'].lower() or 'qformer' in item['path'].lower() or item['path'] in ['LICENSE.txt', 'LICENSE', 'requirements.txt'])], ensure_ascii=False))


if __name__ == '__main__':
    main()
