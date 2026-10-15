"""Record manual reading and validate bounded source/proposal artifacts offline."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT / '.references/multimodal-instruction/rlhfv-primary-v1'
CODE = ROOT / '.references/multimodal-instruction/rlhfv-code-v1'
LEDGER = ROOT / 'research/reading/multimodal-instruction-rlhfv-v1-ledger.json'
REPORT = ROOT / 'research/instruction-rlhfv-acceptance-v1.json'


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def collect(value):
    if isinstance(value, dict):
        if {'path', 'bytes', 'sha256'} <= value.keys():
            yield {key: value[key] for key in ['path', 'bytes', 'sha256']}
        for item in value.values():
            yield from collect(item)
    elif isinstance(value, list):
        for item in value:
            yield from collect(item)


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout


def main():
    assert not LEDGER.exists() and not REPORT.exists()
    manifest_paths = [ROOT / f'research/manifests/multimodal-instruction-rlhfv-{name}-v1.json'
                      for name in ['primary', 'code', 'code-extra']]
    manifests = [read(path) for path in manifest_paths]
    inventory = {}
    for path, manifest in zip(manifest_paths, manifests):
        inventory[path.relative_to(ROOT).as_posix()] = identity(path)
        for expected in collect(manifest):
            assert identity(ROOT / expected['path']) == expected, expected['path']
            inventory[expected['path']] = expected
    page_batches = {
        'main': [(1,3,'b61aaf','Same-condition corrections and conceptual preference decomposition; correction does not certify an optimal answer.'),
                 (4,6,'a0c17e','Weighted score is not ordinary sequence log likelihood; metric denominators and specific34.8% reduction differ.'),
                 (7,10,'03ccc5','Ablations have category-specific exceptions; qualitative errors remain; cited works not read by reading references.')],
        'supplement': [(1,3,'d81424','Sorted hallucination concentration, distillation conditions, token scoring details, evaluation denominator and complete prompt tables viewed.'),
                       (4,6,'4da78d','Remaining evaluation details; gesture and elephant examples read in pixels, author color labels not independently relabeled.'),
                       (7,10,'be4758','Street continued case and kitchen/living-room responses read in full from page images; continuation is not a new sample.')],
    }
    entries = []
    for paper in manifests[0]['papers']:
        assert paper['page_count'] == 10
        batches = page_batches[paper['name']]
        covered = [i for start,end,_,_ in batches for i in range(start,end+1)]
        assert covered == list(range(1,11))
        for key in ['texts','images']:
            assert [item['page'] for item in paper[key]] == covered
        entries.append(dict(kind='paper_pdf', identity=paper['pdf'], status='full_text_and_page_images_read',
                            physical_pages=[1,10], printed_pages=[13807,13816] if paper['name']=='main' else None,
                            batches=[dict(pages=[start,end], evidence=evidence, observation=obs) for start,end,evidence,obs in batches],
                            boundary='Includes figures/tables and embedded response text; cited works and original photo pixels not separately acquired or verified.'))
    for filename, count, revision, observation in [
        ('rlhfv-readme.md',236,'3863e39d5f541db7e3725acd8131ab99221455dc',
         'Full text/code read; current command uses1.1/.1/sum while paper uses5/.5/weighted mean. Historical1.4k and later5.7k releases differ. External images not separately viewed.'),
        ('dataset-card.md',96,'1d8e9804b59e9da64ad7b1e17d505869ab9b2ad3',
         'Full text/schema read; text is serialized preference data; origin_split describes model/task metadata, not train/dev/test.5733 is author-declared, parquet not downloaded; linked images not viewed.')]:
        path=PRIMARY/filename
        assert len(path.read_text(encoding='utf-8').splitlines()) == count
        entries.append(dict(kind='source_document',identity=identity(path),revision=revision,
                            status='full_text_read_external_images_not_read',ranges=[[1,count]],evidence=['517968'],observation=observation))
    source_rows = [
        ('muffin/train/train_muffin.py',[[62,104],[174,302]],['369c7b'],'Reads arguments and paired collator; diff uses shifted padded IDs with min_match_size3. Collator not executed.'),
        ('utils/diff_lib.py',[[1,7],[72,84],[113,178]],['369c7b'],'Short matching blocks filtered; only nonempty spans on both sides retained; pure insertion/deletion need explicit treatment.'),
        ('muffin/train/trainers.py',[[1,20],[83,251]],['be32ab'],'Shifted label mask, weighted sum/mean, reference-relative loss and optional SFT; source comment about beta0 does not describe useful reference-free learning.'),
        ('muffin/data/datasets.py',[[1,85]],['be32ab'],'Same condition creates two answers; file-existence cache has no content identity checks in this path; HF dataset revision unpinned.'),
        ('muffin/train/train_utils.py',[[77,245],[247,276]],['be32ab','73318b'],'One processed image is shared; template dispatch and masking/truncation read; earlier legacy helpers not read.'),
        ('muffin/eval/muffin_inference_logp.py',[[1,284]],['73318b'],'Full file read: shift and gather, chosen/rejected concatenation, per-token cache and contiguous distributed aggregation. No inference executed.'),
        ('script/train/run_RLHFV.sh',[[1,65]],['73318b'],'Full script read: propagates gamma/beta/normalization flags; example batch configuration differs from paper.'),
        ('script/train/ddpo_muffin_PATH.sh',[[1,89]],['73318b'],'Full script read: FSDP/full tune/2048 and3%warm-up; not evidence that paper used these exact current defaults.'),
        ('readme.md',[[222,228]],['73318b'],'Only license section read; research-use notice accompanies external license badges.'),
        ('muffin/data/data_processors.py',[],[],'Acquired only; old TSV path not required for selected HF preference path. No full-repository audit.')]
    for filename,ranges,evidence,observation in source_rows:
        path=CODE/filename
        count=len(path.read_text(encoding='utf-8').splitlines())
        for start,end in ranges:
            assert 1 <= start <= end <= count
        status='not_read' if not ranges else ('full_selected_file_read' if ranges==[[1,count]] else 'partial_selected_file_read')
        entries.append(dict(kind='selected_source_file',identity=identity(path),revision='85d72b4b04035b6b1cf4168814739ae9e5e6e1dc',
                            status=status,ranges=ranges,line_count=count,evidence=evidence,observation=observation))
    tree=read(PRIMARY/'muffin-tree.json')
    lookup={e['path']:e for e in tree['tree']}
    assert not tree['truncated'] and tree['sha']==manifests[1]['commit']
    for manifest in manifests[1:]:
        for record in manifest['records']:
            p=ROOT/record['identity']['path'];raw=p.read_bytes()
            relative=p.relative_to(CODE).as_posix()
            blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
            assert blob==record['git_blob_sha1']==lookup[relative]['sha']
    upstream_readme=(PRIMARY/'rlhfv-readme.md').read_bytes()
    readme_blob=hashlib.sha1(b'blob '+str(len(upstream_readme)).encode()+b'\0'+upstream_readme).hexdigest()
    assert readme_blob==next(e['sha'] for e in read(PRIMARY/'rlhfv-tree.json')['tree'] if e['path']=='readme.md')
    probe=read(ROOT/'research/instruction-rlhfv-probe-v1/report.json')
    assert len(probe['results'])==10 and all(r['passed'] for r in probe['results'])
    for expected in collect(probe):
        assert identity(ROOT/expected['path'])==expected
    candidate_path=ROOT/'research/reading/multimodal-instruction-preference-candidates-v1.json'
    candidates=read(candidate_path)
    assert len(candidates['pairs'])==6
    ids=[p['id'] for p in candidates['pairs']]
    assert len(set(ids))==6 and not any(p['eligible_for_training_now'] for p in candidates['pairs'])
    edit_checks=[]
    for pair in candidates['pairs']:
        if pair['decision']=='needs_review':
            assert 'chosen' not in pair and 'rejected' not in pair
            continue
        assert pair['chosen']!=pair['rejected']
        if pair['feedback_kind']=='segment_correction':
            edited=pair['rejected']
            last_r=last_w=0
            for edit in pair['edits']:
                a,b=edit['rejected_span'];c,d=edit['chosen_span']
                assert 0<=last_r<=a<=b<=len(pair['rejected'])
                assert 0<=last_w<=c<=d<=len(pair['chosen'])
                assert pair['rejected'][a:b]==edit['before'] and pair['chosen'][c:d]==edit['after']
                last_r,last_w=b,d
            for edit in reversed(pair['edits']):
                a,b=edit['rejected_span']
                edited=edited[:a]+edit['after']+edited[b:]
            assert edited==pair['chosen']
            edit_checks.append(pair['id'])
    assert edit_checks==['P01','P02','P05']
    docs=[ROOT/'research/reading/multimodal-instruction-rlhfv-v1.md',
          ROOT/'research/reading/multimodal-instruction-preference-contract-v1.md']
    scripts=[ROOT/f'research/{name}' for name in ['acquire-rlhfv-primary-v1.py','acquire-rlhfv-code-v1.py',
             'probe-rlhfv-preference-v1.py','record-rlhfv-adoption-v1.py']]
    for path in scripts:
        ast.parse(path.read_text(encoding='utf-8'),filename=str(path))
    for path in docs:
        for target in re.findall(r'\]\(([^)]+)\)',path.read_text(encoding='utf-8')):
            if '://' not in target:
                assert (path.parent/target.split('#',1)[0]).exists(),target
    inherited=['research/instruction-obelics-acceptance-v1.json',
               'research/reading/multimodal-instruction-intake-design-v2.md',
               'research/instruction-datawhale-probe-v1/report.json']
    for name in inherited:
        assert (ROOT/name).read_bytes()==git('show',f'HEAD:{name}')
    assert not git('diff','HEAD','--','docs','labs').strip()
    assert not (ROOT/'docs/zh-cn/course/16-multimodal/multimodal-instruction-data.md').exists()
    assert not (ROOT/'labs/102-multimodal-instruction').exists()
    assert not git('ls-files','--','.references/multimodal-instruction/rlhfv-*').strip()
    snapshot_paths=[entry['identity']['path'] for entry in entries]
    assert len(git('check-ignore','--',*snapshot_paths).decode('utf-8').splitlines())==len(snapshot_paths)
    ledger=dict(created_utc=datetime.now(timezone.utc).isoformat(),reader='root',
                reading_is_manual_record_not_inferred_from_download_or_checks=True,entries=entries,
                notes=identity(docs[0]),probe=identity(ROOT/'research/instruction-rlhfv-probe-v1/report.json'),
                limitations=dict(new_unique_datawhale_full_reads=0,independent_review=False,
                                 source_functions_executed=11,source_module_imports=False,source_collator_execution=False,
                                 tokenizer_or_model_forward=False,dataset_parquet_or_weights_downloaded=False,gpu_or_paid_api=False),
                next='Create full original image/SFT specifications and evidence binding, then freeze Lab102 inputs. No need to reread these PDFs or broaden the upstream audit.')
    LEDGER.write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for path in docs+scripts+[candidate_path,LEDGER,ROOT/'research/instruction-rlhfv-probe-v1/reference.json',ROOT/'research/instruction-rlhfv-probe-v1/report.json']:
        inventory[path.relative_to(ROOT).as_posix()]=identity(path)
    result=dict(created_utc=datetime.now(timezone.utc).isoformat(),base_commit=git('rev-parse','HEAD').decode().strip(),
                status='passed_selected_source_and_candidate_consistency_checks',
                checks=dict(pdf_reading_record_pages=[10,10],ledger_entries=len(entries),selected_source_blobs=10,readme_blob=True,
                            selected_source_full_files=3,selected_source_partial_files=6,selected_source_unread_files=1,
                            source_document_full_text_files=2,bounded_cpu_checks=10,author_candidates=6,
                            correction_replay_passed=edit_checks,unresolved_preference_candidates=1,
                            assets_rendered=False,eligible_training_candidates_now=0,
                            scripts_ast=len(scripts),inherited_artifacts_unchanged=inherited,docs_labs_unchanged=True),
                identities=list(inventory.values()),
                limits='Checks establish identity, record consistency, source-probe results and candidate string edits; they do not verify nonexistent assets, tokenizer mapping, training quality, independent review, chapter or site completion.')
    REPORT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(ledger=identity(LEDGER),report=identity(REPORT),identities=len(inventory),checks=result['checks'])))


if __name__=='__main__':
    main()
