"""Verify the actually staged license files, asset notices and all reader-side ZIPs offline."""
from collections import Counter
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
from part17_reader_zip import HERE, ROOT, digest, read, write

SELF = Path(__file__).resolve()
driver = import_module('catalog-edition-20261227-reader')
site_credits = import_module('site-notices')


def main(work):
    site,record,proof = driver.locate(work)
    reader,_ = driver.build.locate(work)
    script = Path('scripts/experiment-notices.py')
    assert digest(reader/script)==digest(ROOT/script)
    driver.build.prev.verify(reader,record['source'])
    with TemporaryDirectory(dir=work,prefix='credits-') as folder:
        out = Path(folder)/'report.json'
        subprocess.run([sys.executable,'-B','-I','-S','-X','utf8',script,'--report',out],
                       cwd=reader,check=True,timeout=600)
        data = read(out)
        raw_report = digest(out)
    assert not Path(folder).exists()
    assert data['driver']==digest(reader/script)
    assert data['book']==digest(reader/'LICENSE.md') and data['notice']==digest(reader/'THIRD_PARTY_NOTICES.md')
    assert data['plan']==digest(reader/'scripts/pages-downloads.json')
    assert data['size_index_sha256']==digest(reader/'docs/.vitepress/zip-sizes.json')
    assert data['checksums']==digest(site/'pages/labs/archive-checksums.txt')
    notices = site/'pages/notices'
    for filename,checksum in data['outputs'].items():
        assert digest(notices/filename)==checksum
    assert (notices/'experiment-packages.txt').read_bytes().startswith(b'\xef\xbb\xbf')
    assert data['outputs']['BOOK-LICENSE.txt']==data['book']
    assert data['outputs']['THIRD_PARTY_NOTICES.txt']==data['notice']
    moves = {r['path']:r['name'] for r in read(site/'manifest.json')['release']}
    assert len(moves)==proof['site']['remote']==29
    assert len(data['active'])==200 and len(data['history'])==20
    totals = Counter()
    supplements = []
    embedded = Counter()
    archived = {row['path']:row['sha256'] for row in data['history']}
    for row in data['active']:
        path = row['path']
        moved = path in moves
        loc = site/'release'/moves[path] if moved else site/'pages'/path
        assert not moved or not (site/'pages'/path).exists()
        assert row['delivery']==('attachment' if moved else 'site')
        assert digest(loc)==row['sha256'] and loc.stat().st_size==row['bytes']
        totals[row['delivery']]+=1
        if row['supplement']:
            supplements.append(path)
        for part in row['nested']:
            if 'historical_path' in part:
                assert part['sha256']==archived[part['historical_path']]
                embedded[part['historical_path']]+=1
    assert totals=={'site':171,'attachment':29}
    assert not any((site/'pages'/name).exists() for name in archived)
    site_credits.ROOT = reader
    deps = site_credits.verify(site/'pages')
    included = deps['packages']
    assert len(included)==63 and sum(bool(r['original']) for r in included.values())==62
    assert included['fastdom@1.0.12']['supplement']=='notices/fastdom-MIT.txt'
    remaining = {p.name:digest(p) for p in notices.iterdir() if p.is_file()}
    assert remaining[site_credits.DEPENDENCIES]==deps['files'][site_credits.DEPENDENCIES]['sha256']
    for key,value in remaining.items():
        if key!=site_credits.DEPENDENCIES:
            assert digest(reader/'docs/public/notices'/key)==value
    driver.build.prev.verify(reader,record['source'])
    result = dict(program=digest(SELF),inspector=data['driver'],credits=digest(Path(site_credits.__file__)),
                  commit=record['source'],manifest=record['manifest'],zipReport=raw_report,
                  documentFiles=remaining,packages=included,active=data['counts'],history=len(archived),
                  historicalInside=embedded,downloadLocations=totals,supplements=sorted(supplements),
                  book=data['book'],notice=data['notice'],uploaded=False)
    write(work/'notices-checked.json',result)
    print(len(remaining),len(included),data['counts'],len(embedded),len(supplements),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    driver.build.repo.last.shell()
    main(Path(sys.argv[1]).resolve(strict=True))
