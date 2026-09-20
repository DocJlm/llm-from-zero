"""Freeze and verify the R1 reading packet. No network, model execution, or scientific experiment."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / 'research/reading/r1-primary-freeze.json'
STATUS = ROOT / 'research/manifests/r1-primary-reading-status.json'
EXPECTED_PDFS = {
    '.references/r1-primary/arxiv-v2.pdf': 'b191b0a365a64b4ab2791d117069ed17a2933d03554a662ced58b37df52018f4',
    '.references/r1-primary/arxiv-v1.pdf': '52d8ca3ac93e88cef9944e1fd03b0e04aec5954495a8250fb2fadf8fa20a4dad',
}
V2_IMAGES = [3,4,5,6,7,8,9,15,16,17,19,21,22,23,24,25,26,27,35,36,37,38,39,41,42,43,44,48,49,51,52,54,55,56,57,58,59,60,61,62,*range(66,79)]
V1_IMAGES = [5,7,8,9,13,14,15]

def record(path):
    data = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest()}

def structural_checks():
    ledger = (ROOT/'research/reading/r1-primary-v2-pages.md').read_text(encoding='utf-8')
    pages = [int(x) for x in re.findall(r'^\|(\d+)\|', ledger, flags=re.M)]
    assert pages == list(range(1,87)), pages
    index = (ROOT/'research/reading/r1-primary-figures-tables.md').read_text(encoding='utf-8')
    figure_part = index.split('## 18幅图')[1].split('## 32张表')[0]
    table_part = index.split('## 32张表')[1].split('## 8个Listing')[0]
    listing_part = index.split('## 8个Listing')[1]
    for part, total in [(figure_part,18),(table_part,32),(listing_part,8)]:
        ids = [int(x) for x in re.findall(r'^\|(\d+)\|',part,flags=re.M)]
        assert ids == list(range(1,total+1)), (total,ids)
    for rel, expected in EXPECTED_PDFS.items():
        assert record(ROOT/rel)['sha256'] == expected, rel
    for version, total in [('v2',86),('v1',22)]:
        directory = ROOT/'.references/r1-primary'/('arxiv-'+version)
        assert len(list(directory.glob('page-???.txt'))) == total
        assert len(list(directory.glob('page-???.png'))) == total
    assert (ROOT/'.references/r1-primary/arxiv-v2/page-052-hi.png').is_file()
    current = (ROOT/'.references/r1-primary/arxiv-current.html').read_text(encoding='utf-8')
    assert 'last revised 4 Jan 2026' in current
    assert 'Sun, 4 Jan 2026 03:57:36 UTC' in current
    tree = json.loads((ROOT/'.references/r1-primary/github-tree.json').read_text(encoding='utf-8'))
    assert tree['truncated'] is False
    return {'v2_page_rows':86,'figures':18,'tables':32,'listings':8,
            'v2_viewed_image_pages':len(V2_IMAGES),'v1_viewed_image_pages':len(V1_IMAGES),
            'pdf_sha_matches':2,'v2_latest_metadata_snapshot_verified':True,
            'scientific_or_model_result_validation':False}

def create():
    if FREEZE.exists() or STATUS.exists():
        raise FileExistsError('Packet already created; use --verify without rewriting it.')
    checks = structural_checks()
    reading = {
        'created_utc':datetime.now(timezone.utc).isoformat(),
        'author':'rl_foundations_primary',
        'latest_official_arxiv_snapshot':'2501.12948v2, 2026-01-04 03:57:36 UTC',
        'v2':{'read_pages':list(range(1,87)), 'body_and_appendix_pages':[1,78],
              'bibliography_pages':[79,86], 'viewed_image_pages':V2_IMAGES,
              'page_52_method':'high-resolution PNG visually read; TXT glyph extraction unusable',
              'cited_works_read_by_merely_reading_references':False},
        'v1':{'read_pages':list(range(1,17)), 'viewed_image_pages':V1_IMAGES,
              'pages_17_to_22':'only first two lines inspected for scope; not full read'},
        'nature_html':{'read_line_ranges':[[1,100],[623,1014],[2136,2253]],
                       'scope':'technical main text, full Methods, data/code availability, extended-data captions, version and rights metadata',
                       'separate_supplement_and_peer_review':'not downloaded or read'},
        'github':{'commit':'0cf78561f1d51c84a21b2190626b21116d5c68bb',
                  'fully_read_files':['README.md','LICENSE'],'tree':'complete metadata tree read, not source audit'},
        'zenodo':{'doi':'10.5281/zenodo.15753193','metadata_read':True,
                  'archive_download':'HTTP403; no ZIP saved and no internal files read',
                  'tag_tree_attempt':'GitHub unauthenticated rate limit; no file saved'},
        'no_model_calls':True,'no_weights_downloaded':True,'no_upstream_execution':True,
        'no_numerical_experiments':True,'structural_checks':checks,
        'initial_acquisition_statuses':'Historical acquired/unread snapshots remain unchanged; this file records later actual reading.'
    }
    STATUS.write_text(json.dumps(reading,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    products = []
    for directory in [ROOT/'research',ROOT/'research/manifests',ROOT/'research/reading']:
        products.extend(p for p in directory.glob('r1-primary-*') if p.is_file() and p != FREEZE)
    sources = sorted(p for p in (ROOT/'.references/r1-primary').rglob('*') if p.is_file())
    dependency = ROOT/'research/reading/grpo-primary-deepseekmath-notes.md'
    packet = {'created_utc':datetime.now(timezone.utc).isoformat(),'scope':'R1 primary reading/version packet only',
              'products':[record(p) for p in sorted(set(products))],
              'uncommitted_cached_sources':[record(p) for p in sources],
              'read_only_dependencies':[record(dependency)],'structural_checks':checks,
              'limits':'Hashes and indices prove consistency, not reading comprehension or scientific truth.'}
    FREEZE.write_text(json.dumps(packet,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return packet

def verify():
    packet = json.loads(FREEZE.read_text(encoding='utf-8'))
    for group in ['products','uncommitted_cached_sources','read_only_dependencies']:
        for item in packet[group]:
            assert record(ROOT/item['path']) == item, item['path']
    assert structural_checks() == packet['structural_checks']
    return packet

if __name__ == '__main__':
    packet = verify() if sys.argv[1:] == ['--verify'] else create()
    print(json.dumps({'status':'verified' if sys.argv[1:] else 'frozen',
                      'products':len(packet['products']),
                      'cached_sources':len(packet['uncommitted_cached_sources']),
                      'dependencies':len(packet['read_only_dependencies']),
                      'freeze_sha256':record(FREEZE)['sha256'],
                      'checks':packet['structural_checks']},ensure_ascii=False,indent=2))
