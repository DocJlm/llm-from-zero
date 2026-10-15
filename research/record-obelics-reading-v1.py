"""Serialize the author's completed reading log; this script cannot perform reading."""
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / 'research/reading/multimodal-instruction-obelics-v1-ledger.json'
ARITHMETIC = ROOT / 'research/instruction-obelics-arithmetic-v1.json'


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def load(name):
    return json.loads((ROOT / f'research/manifests/multimodal-instruction-obelics-{name}-v1.json').read_text(encoding='utf-8'))


def main():
    assert not LEDGER.exists() and not ARITHMETIC.exists()
    main_batches = [
        (1, 4, '8314cd', 'Occurrence count is not unique images or instruction count; ordered extraction is still lossy.'),
        (5, 8, '6f9c13', 'Figure3 uses an image-weighted denominator; sample inspection and Wikipedia perplexity do not certify all data.'),
        (9, 12, 'f5bd8a', 'Table2 mixes metric units and shot settings; missing tasks are not zero scores.'),
        (13, 16, 'faa895', 'Bibliographic entries read; their cited papers have not thereby been read.'),
        (17, 20, '731549', 'References and checklist read; author declarations do not replace adopted-source verification.'),
    ]
    supplement_batches = [
        (1, 4, '63f8a6', 'A1 and Table3 distinguish paragraph versus document filters; thresholds are not all uniformly stricter.'),
        (5, 8, '2f988f', 'End of deduplication and Figures7-9; embedded webpage prose required later enlarged views.'),
        (9, 12, '2c711c', 'Figure10 and Tables4-5 distinguish layout, domain distribution and topic description from label quality.'),
        (13, 16, '0eecbb', 'Table6 topic entries read; clustering labels are corpus descriptions, not a course plan.'),
        (17, 20, '63757f', 'Further Table6 entries read; topic frequencies do not establish balanced instruction tasks.'),
        (21, 24, '4150f3', 'Table6 completed; aggregate topic labels cannot verify individual image-text factual support.'),
        (25, 28, 'b7ea51', 'A3/A4, Tables7-11: remaining risks, frozen backbones, token mixture units and evaluation conditions.'),
        (29, 31, '37cd1e', 'A4.5/Figure11 and A5: axes and task-specific trends; dataset terms differ from underlying-content rights.'),
    ]
    entries = []
    for name, batches, offset in [('primary', main_batches, 0), ('supplement', supplement_batches, 20)]:
        source = load(name)
        entries.append(dict(
            kind='paper_pdf', identity=source['pdf'], acquisition_manifest=identity(ROOT / f'research/manifests/multimodal-instruction-obelics-{name}-v1.json'),
            status='full_text_and_page_images_read', physical_pages=[1, source['page_count']],
            printed_pages=[1 + offset, source['page_count'] + offset],
            batches=[dict(physical_pages=[start, end], printed_pages=[start + offset, end + offset],
                          text_and_page_image_evidence=evidence, observation=observation)
                     for start, end, evidence, observation in batches],
            boundaries=['Referenced works not read by reading their citation entries.',
                        'Embedded websites not visited; Figure10 miniature image texts not claimed all legible.',
                        'Author results are not locally reproduced model measurements.']))
    source_records = {}
    for name in ['code', 'code-extra', 'threshold']:
        for record in load(name)['records']:
            source_records[record['identity']['path'].split('/obelics-code-v1/', 1)[1]] = record
    code_rows = [
        ('obelics/processors/pre_extraction_simplificator.py', [[1, 181]], ['aa2e6d'], 'Depth-first nodes and consecutive text merging; imported media helper and separator constants not read.'),
        ('obelics/processors/web_document_extractor.py', [[1, 107], [208, 320]], ['709d65'], 'Aligned text/image/metadata slots, unique download URLs versus ordered occurrences, missing-image slots, contiguous validation shards; other ranges unread.'),
        ('obelics/processors/web_document_line_deduplication.py', [[1, 147]], ['2685f0'], 'Generic class uses count>1 and removes aligned empty-text slots; not the numbered pipeline threshold.'),
        ('build_obelics/09_04_get_domain_to_duplicated_texts.py', [[1, 115]], ['cf63b6'], 'Counts paragraph occurrences per domain and first retains count>1 candidates; not distinct-document counting.'),
        ('build_obelics/09_05_merge_domain_to_duplicated_texts_sharded.py', [[1, 115]], ['cf63b6'], 'Line93 further filters counter>2 and writes new dictionary; excludes the document separator placeholder.'),
        ('build_obelics/09_06_line_dedup.py', [[1, 115]], ['d8ce6f', '6f2ab7'], 'Line22 reads the new dictionary; exact paragraphs removed while empty text slots remain.'),
        ('build_obelics/11_01_create_set_img_urls.py', [[1, 67]], ['d8ce6f'], 'Sorted unique image-src set is concatenated; order and multiplicity are not represented.'),
        ('build_obelics/11_02_get_docs_to_remove_by_set_img_urls_dedup.py', [[1, 106]], ['01a455'], 'Same-key URL/WARC pairs sorted by filename; last retained, without an independent timestamp verification here.'),
        ('requirements.txt', [[1, 29]], ['d8ce6f'], 'Mostly unpinned dependencies, no upstream environment installed.'),
        ('LICENSE', [[1, 201]], ['cd58c9'], 'Apache2 code license read in full; does not license every underlying dataset image.'),
    ]
    for name, ranges, evidence, observation in code_rows:
        record = source_records[name]
        lines = len((ROOT / record['identity']['path']).read_text(encoding='utf-8').splitlines())
        full = ranges == [[1, lines]]
        entries.append(dict(kind='selected_source_file', identity=record['identity'], url=record['url'],
                            revision='c50923f346abda02aa35fb48872266ac5dc8d896',
                            status='full_selected_file_read' if full else 'partial_selected_file_read',
                            line_count=lines, ranges=ranges, evidence=evidence, observation=observation,
                            upstream_executed=False))
    detail_dir = ROOT / '.references/multimodal-instruction/obelics-supplement-v1/detail'
    detail = dict(source_pdf=load('supplement')['pdf'], physical_pages=[6, 7, 8], figures=[7, 8, 9],
                  dpi=450, crop_x=650, crop_width=2400,
                  regions=dict(top=dict(y=430, height=2100), bottom=dict(y=2530, height=1900)),
                  images=[identity(path) for path in sorted(detail_dir.glob('*.png'))],
                  render_evidence=['2a50d6', '2685f0'], actual_view_evidence=['aa2e6d'],
                  status='all_six_viewed',
                  observation='Birding travel, business advice and film speculation examples read as embedded corpus examples, not verified factual claims.',
                  display_limitation='Tool rescaled 2400x2100 to1682x1472 and 2400x1900 to1778x1408; text of Figures7-9 legible, external originals not visited.')
    ledger = dict(created_utc=datetime.now(timezone.utc).isoformat(), reader='root',
                  status='author_reading_completed_for_selected_scope', reading_is_human_record_not_generated_by_validation=True,
                  entries=entries, enlarged_embedded_figures=detail,
                  resolved_question='Numbered09_04 count>1 candidates are filtered by09_05 counter>2 and consumed by09_06; the final threshold agrees with the paper. Generic helper remains different.',
                  unresolved_questions=['A4 longer-sequence prose versus Table8 both1024; not adopted as a comparative fact.',
                                        'Optimizer naming would need exact configuration if used for replication; not adopted here.'],
                  limitations=dict(independent_review=False, new_unique_datawhale_full_reads=0,
                                   downloaded_weights=0, downloaded_dataset_rows=0, upstream_execution=False,
                                   model_forward=False, gpu_or_paid_api=False, full_repository_read=False,
                                   rlhfv_paper_read=False),
                  notes=identity(ROOT / 'research/reading/multimodal-instruction-obelics-v1.md'),
                  design=identity(ROOT / 'research/reading/multimodal-instruction-intake-design-v2.md'),
                  record_script=identity(Path(__file__).resolve()))
    LEDGER.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    # Manually transcribed maxima from the already read Table2. No model inference.
    idefics = ['99.7', '64.5', '57.9', '49.6', '28.3', '43.7', '51.8']
    openflamingo = ['99.5', '65.8', '54.8', '42.7', '29.1', '44.0', '54.7']
    expected_averages = [Fraction('56.5'), Fraction('55.8')]
    computed = [sum(map(Fraction, row)) / 7 for row in [idefics, openflamingo]]
    assert computed == expected_averages
    mixture = list(map(Fraction, ['73.85', '6.15', '17.18', '2.82']))
    assert sum(mixture) == 100 and sum(mixture[:2]) == 80 and sum(mixture[2:]) == 20
    weighted = Fraction(2 + 18, 2 + 6)
    sample_mean = (Fraction(2, 2) + Fraction(18, 6)) / 2
    assert weighted == Fraction(5, 2) and sample_mean == 2
    arithmetic = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='arithmetic_only_no_model_results',
                      paper=load('primary')['pdf'], supplement=load('supplement')['pdf'],
                      table2=dict(transcription='Manual maxima across available shot settings, seven shared tasks excluding VisDial.',
                                  task_order=['COCO', 'Flickr30k', 'VQAv2', 'OKVQA', 'TextVQA', 'VizWiz', 'HatefulMemes'],
                                  rows=dict(idefics9b=idefics, openflamingo9b=openflamingo),
                                  expected=['56.5', '55.8'], actual=[str(float(x)) for x in computed],
                                  caveat='Heterogeneous metrics, independently selected shot settings; not one shared evaluation configuration.'),
                      table10=dict(unit='effective text tokens', values=['73.85', '6.15', '17.18', '2.82'],
                                   order=['OBELICS', 'Wikipedia', 'LAION', 'PMD'], total=str(sum(mixture)),
                                   web=str(sum(mixture[:2])), pairs=str(sum(mixture[2:]))),
                      original_examples=dict(long_record_fraction='1/4', long_target_fraction=str(Fraction(6, 3*2+6)),
                                             loss_sums=[2, 18], target_counts=[2, 6], token_mean=str(weighted), sample_mean=str(sample_mean),
                                             attribution='Author-given arithmetic examples; no logits or training logs.'),
                      script=identity(Path(__file__).resolve()))
    ARITHMETIC.write_text(json.dumps(arithmetic, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(ledger=identity(LEDGER), entries=len(entries), arithmetic=identity(ARITHMETIC))))


if __name__ == '__main__':
    main()
