"""Audit pinned manifests against actual reading ledgers. Does not mark files read."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reference_url_evidence import url_fields
import collections
import hashlib
import json
import posixpath
import re
import urllib.parse

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / 'research/reading'
REPOS = 'unlock-deepseek hello-gpu self-llm handy-ollama llm-deploy zero-to-sglang llm-universe llm-cookbook all-in-rag hello-agents start-mllm'.split()
IMG = {'.png', '.jpg', '.jpeg', '.svg', '.webp', '.gif', '.ico', '.emf'}
AV = {'.mp4', '.mp3', '.m4a', '.ogg', '.wav', '.webm'}

def dump(name, value):
    (R/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def lines(name, values):
    (R/name).write_text(''.join(json.dumps(x, ensure_ascii=False)+'\n' for x in values), encoding='utf-8')

def pending_role(repo, path):
    p = Path(path)
    ext = p.suffix.lower()
    if ext in IMG or (repo.endswith('handy-ollama') and path.startswith('docs/images/')):
        return 'image_no_individual_visual_record'
    if ext in AV:
        return 'audio_video_no_viewing_record'
    if repo.endswith('hello-gpu') and ext == '.vue' and (path.startswith('docs/part2-kernels/') or path.startswith('docs/components/')):
        return 'teaching_visualization_source_pending'
    if repo.endswith('handy-ollama') and 'Java_API_example/' in path and ext in {'.java', '.xml', '.properties'}:
        return 'java_client_and_configuration_pending'
    if path.endswith('.cypher'):
        return 'graph_import_companion_pending'
    if '/evidence/' in path and ext == '.csv':
        return 'author_measurement_table_not_individually_recorded'
    if ext in {'.csv','.tsv','.srt','.vtt','.jsonl','.xlsx','.xls','.pkl','.pickle','.parquet','.db','.sqlite3','.npy','.bin','.pt','.pth','.onnx','.gz'}:
        return 'data_or_binary_artifact_not_read'
    if '.env' in p.name or p.name=='env.example':
        return 'environment_template_not_read'
    if ext=='.excalidraw':
        return 'editable_diagram_source_not_reviewed'
    if ext in {'.opml','.ps1'} or p.name.endswith('.yaml.example'):
        return 'application_support_configuration_not_read'
    if ext=='.zip':
        return 'archive_content_not_inventoried'
    if p.name in {'LICENSE','mvnw','mvnw.cmd','Dockerfile','pytest.ini'} or p.name.startswith('.') or ext in {'.lock','.import','.uid','.bak'}:
        return 'repository_build_or_generated_metadata_not_read'
    if path.startswith('docs/.vitepress/') or path.startswith('scripts/'):
        return 'site_or_maintenance_source_not_read'
    if '/frontend/' in path or ext in {'.tscn','.css'}:
        return 'application_ui_source_not_read'
    return 'unclassified_unread_requires_role_review'

records = {}
all_rows = []
for f in sorted(R.glob('systems-batch*.jsonl')):
    for n, line in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
        row = json.loads(line)
        key = (row['repository'], row['path'])
        assert key not in records, key
        row = dict(row, ledger=f.name, ledger_line=n)
        records[key] = row
        all_rows.append(row)
batch_count = len(all_rows)
for n, line in enumerate((R/'systems-triage.jsonl').read_text(encoding='utf-8').splitlines(), 1):
    row = json.loads(line)
    key = (row['repository'], row['path'])
    records.setdefault(key, dict(row, ledger='systems-triage.jsonl', ledger_line=n))

old_partial = []
for f in R.glob('systems-partial*.jsonl'):
    for line in f.read_text(encoding='utf-8').splitlines():
        row = json.loads(line)
        current = records.get((row['repository'],row['path']))
        old_partial.append({'repository':row['repository'],'path':row['path'], 'old_ledger':f.name,
                            'superseded':current is not None, 'current_ledger':current['ledger'] if current else None,
                            'current_status':current['status'] if current else 'partial'})
        if not current:
            records[(row['repository'],row['path'])] = dict(row,ledger=f.name)

coverage = []
media = []
pending = []
repo_summary = []
nb_outputs = []
nb_parse_failures = []
hash_failures = []
unmapped_records = set(records)
for name in REPOS:
    m = json.loads((ROOT/f'research/manifests/datawhalechina--{name}.json').read_text(encoding='utf-8'))
    local = []
    for item in m['files']:
        key = (m['repository'], item['path'])
        row = records.get(key)
        unmapped_records.discard(key)
        source = ROOT/'.references'/m['repository']/item['path']
        sha = item.get('sha256')
        if item['download_state'] == 'downloaded':
            raw = source.read_bytes()
            if hashlib.sha256(raw).hexdigest() != sha:
                hash_failures.append(list(key))
            if source.suffix.lower() == '.ipynb':
                try:
                    nb = json.loads(raw.decode('utf-8-sig'))
                    for cell_i, cell in enumerate(nb.get('cells', [])):
                        for output_i, output in enumerate(cell.get('outputs', [])):
                            for mime in output.get('data', {}):
                                if mime.startswith(('image/', 'audio/', 'video/')) or mime in {'text/html','application/javascript'}:
                                    nb_outputs.append({'repository':m['repository'],'path':item['path'], 'cell':cell_i,
                                                       'output':output_i,'mime':mime, 'visual_scope':'not reconciled to individual visual-review evidence; not newly viewed by this audit'})
                except (ValueError,UnicodeError) as e:
                    nb_parse_failures.append({'repository':m['repository'],'path':item['path'],'error':str(e)})
        if row:
            assert row['commit'] == m['commit']
        rec = dict(repository=m['repository'],commit=m['commit'],path=item['path'],bytes=item['bytes'],
                   blob_sha=item['blob_sha'],sha256=sha,download_state=item['download_state'],
                   reading_status=row['status'] if row else 'unrecorded',
                   record_kind=row.get('record_kind','triaged_upstream_stub') if row else None,
                   ledger=row['ledger'] if row else None,ledger_line=row.get('ledger_line') if row else None,
                   read_scope=row.get('read_scope') if row else 'No individual reading record. Filename role below is triage, not proof of contents.',
                   pending_role=None if row else pending_role(m['repository'],item['path']))
        local.append(rec)
        coverage.append(rec)
        if source.suffix.lower() in IMG|AV or (name=='handy-ollama' and item['path'].startswith('docs/images/') and not source.suffix):
            media.append(rec)
        if not row:
            pending.append(rec)
    repo_summary.append(dict(repository=m['repository'],commit=m['commit'],tree_complete=m['tree_complete'],
                             files=len(local), downloaded=sum(x['download_state']=='downloaded' for x in local),
                             reading_status=dict(collections.Counter(x['reading_status'] for x in local)),
                             independent_articles=sum(x['record_kind']=='independent_article' and x['reading_status']=='full_text_read' for x in local),
                             unrecorded_roles=dict(collections.Counter(x['pending_role'] for x in local if x['pending_role']))))

exceptions = []
for key, row in records.items():
    if row['status']=='partial' or 'incomplete_upstream' in row.get('record_kind','') or row['ledger']=='systems-triage.jsonl':
        exceptions.append(row)
duplicates = [x for x in all_rows if x['status']=='duplicate']
required = ['repository','commit','path','status','read_scope','knowledge_points','writing_observations','technical_caveats','course_mapping']
missing = [{'ledger':x['ledger'],'path':x['path'],'missing':[f for f in required if f not in x or not x[f]]}
           for x in records.values() if any(f not in x or not x[f] for f in required)]
media_lookup = {(x['repository'],x['path']):x for x in media}
asset_refs=[]
for row in all_rows:
    path=row['path']
    if Path(path).suffix.lower() not in {'.md','.ipynb'}:
        continue
    source=ROOT/'.references'/row['repository']/path
    if not source.exists():
        continue
    text=source.read_text(encoding='utf-8-sig')
    if path.endswith('.ipynb'):
        try:
            text='\n'.join(''.join(c.get('source',[])) for c in json.loads(text).get('cells',[]))
        except ValueError:
            continue
    refs=re.findall(r'!\[[^\]]*\]\(([^\n]+?)\)',text)+re.findall(r'<(?:img|video|audio|source)\b[^>]*?src\s*=\s*[\'\"]([^\'\"]+)[\'\"]',text,re.I)
    # Static asset imports matter: some prose uses <a :href="imageVariable">.
    # Import presence identifies a dependency candidate, not proof of rendering/viewing.
    imported_assets = re.findall(r"import\s+\w+\s+from\s+[\'\"]([^\'\"]+)[\'\"]", text)
    refs += [t for t in imported_assets if Path(urllib.parse.urlsplit(t).path).suffix.lower() in IMG|AV]
    refs = list(dict.fromkeys(refs))
    for target in refs:
        target=target.strip().strip('<>')
        if target.startswith('data:'):
            continue
        parsed=urllib.parse.urlsplit(target)
        rec={'repository':row['repository'],'source_path':path,'source_record_kind':row.get('record_kind'),**url_fields(target=target),'evidence':'lexical image/media tag or static asset import only, not pixel/audio/video review'}
        if parsed.scheme or parsed.netloc:
            rec['scope']='external_media_not_reconciled_to_visual_evidence'
            # Some pinned tutorials spell their own image path as a raw GitHub
            # main/master URL, often with different repository-name casing.
            # Associate only a known same-repository path with this snapshot.
            # This does NOT verify the live branch URL or mark its bytes viewed.
            parts=urllib.parse.unquote(parsed.path).lstrip('/').split('/',3)
            if (parsed.hostname or '').lower() == 'raw.githubusercontent.com' and len(parts)==4:
                owner,repo_name,ref,raw_path=parts
                known_ref=ref in {'main','master'} or bool(re.fullmatch(r'[0-9a-fA-F]{40}',ref))
                if known_ref and f'{owner}/{repo_name}'.casefold()==row['repository'].casefold():
                    found=media_lookup.get((row['repository'],raw_path))
                    if found:
                        rec.update(resolved_path=raw_path,scope='same_repo_raw_url_path_mapped_to_pinned_snapshot',
                                   referenced_ref=ref,live_url_bytes_verified=False,
                                   mapping_caveat='Path association only; pinned snapshot bytes may differ from the linked live branch or other commit.')
                        found.setdefault('source_references',[]).append({'path':path,'record_kind':row.get('record_kind'),
                            'mapping':'same_repo_raw_url_path_to_snapshot','referenced_ref':ref,'live_url_bytes_verified':False})
        else:
            p=posixpath.normpath(posixpath.join(posixpath.dirname(path),urllib.parse.unquote(parsed.path)))
            found=media_lookup.get((row['repository'],p))
            rec.update(resolved_path=p,scope='local_manifest_match' if found else 'unresolved_local_reference')
            if found:
                found.setdefault('source_references',[]).append({'path':path,'record_kind':row.get('record_kind')})
        asset_refs.append(rec)
supplement_roles={'teaching_visualization_source_pending','java_client_and_configuration_pending','graph_import_companion_pending'}
lines('systems-coverage-supplement-queue.jsonl',[x for x in pending if x['pending_role'] in supplement_roles])
summary = dict(audit_date='2026-09-20',scope='Only eleven pinned Datawhale repository snapshots; external links and root paper research are not included.',
               batch_records=batch_count,unique_recorded_paths=len(records),manifest_files=len(coverage),
               status_counts=dict(collections.Counter(x['reading_status'] for x in coverage)),
               batch_record_kind_counts=dict(collections.Counter(x.get('record_kind') for x in all_rows)),
               independent_complete_articles=sum(x.get('record_kind')=='independent_article' and x['status']=='full_text_read' for x in all_rows),
               downloaded_files=sum(x['download_state']=='downloaded' for x in coverage),hash_failures=hash_failures,
               unrecorded_files=len(pending),unrecorded_role_counts=dict(collections.Counter(x['pending_role'] for x in pending)),
               media_files=len(media),media_no_individual_record=sum(x['reading_status']=='unrecorded' for x in media),
               media_unrecorded_referenced_from_independent_articles=sum(x['reading_status']=='unrecorded' and any(s['record_kind']=='independent_article' for s in x.get('source_references',[])) for x in media),
               media_reference_extraction_scope='Lexical Markdown/HTML tags plus static asset imports; same-repo raw GitHub main/master/40-hex-ref paths map to pinned snapshot paths with explicit live-byte-unverified labels. Not exhaustive dynamic bindings/URLs/attachments, not external link availability or visual review.',
               same_repo_raw_media_path_associations=sum(x['scope']=='same_repo_raw_url_path_mapped_to_pinned_snapshot' for x in asset_refs),
               notebook_output_payloads=dict(collections.Counter(x['mime'] for x in nb_outputs)),notebook_parse_failures=nb_parse_failures,
               unmapped_records=sorted(list(unmapped_records)),required_field_omissions=missing,old_partial_records=old_partial,
               repository_summaries=repo_summary,all_reading_complete=False,image_audio_video_review_complete=False,
               methodology='No upstream code executed. Hash/JSON inspection is computational integrity checking, not semantic reading. full_text_read scope remains bounded by each ledger, not every image/external dependency. Unrecorded roles are preliminary filename classifications, not blanket exclusions.')
lines('systems-corpus-coverage-audit.jsonl',coverage)
lines('systems-corpus-unrecorded-paths.jsonl',pending)
lines('systems-corpus-media-audit.jsonl',media)
lines('systems-corpus-notebook-rich-outputs.jsonl',nb_outputs)
lines('systems-corpus-media-textual-references.jsonl',asset_refs)
lines('systems-corpus-exceptions.jsonl',exceptions)
lines('systems-corpus-duplicate-mappings.jsonl',duplicates)
dump('systems-corpus-audit-summary.json',summary)
print(json.dumps({k:v for k,v in summary.items() if k not in {'repository_summaries','batch_record_kind_counts','old_partial_records'}},ensure_ascii=False,indent=2))
