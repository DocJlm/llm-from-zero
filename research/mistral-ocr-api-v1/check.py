"""Check published schema fields and calculate the mean of the five printed preferences."""
import ast
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
manifest = json.loads((ROOT/'research/manifests/mistral-ocr-api-20261114.json').read_bytes())
source = ROOT/manifest['snapshot']
for filename, item in manifest['files'].items():
    raw = (source/filename).read_bytes()
    assert len(raw)==item['bytes'] and sha256(raw).hexdigest()==item['sha256'], filename


def definitions(name):
    tree = ast.parse((source/(name+'.py')).read_bytes())
    return {n.name:n for n in tree.body if isinstance(n,ast.ClassDef)}


def fields(filename, name):
    return {n.target.id:ast.unparse(n.value) if n.value is not None else None
            for n in definitions(filename)[name].body if isinstance(n,ast.AnnAssign)}


request = fields('ocrrequest','OCRRequest')
page = fields('ocrpageobject','OCRPageObject')
text = fields('ocrtextblock','OCRTextBlock')
table = fields('ocrtableblock','OCRTableBlock')
confidence = fields('ocrblockconfidencescores','OCRBlockConfidenceScores')
word = fields('ocrconfidencescore','OCRConfidenceScore')
dimensions = fields('ocrpagedimensions','OCRPageDimensions')
assert request['include_blocks']=='True' and request['confidence_scores_granularity']=='UNSET'
assert page['dimensions'] is None and page['blocks']==page['confidence_scores']=='UNSET'
assert confidence==dict.fromkeys(['average_content_confidence_score','minimum_content_confidence_score','block_type_confidence_score'],'UNSET')
corners=['top_left_x','top_left_y','bottom_right_x','bottom_right_y']
assert all(text[k] is None and table[k] is None for k in corners)
assert table['table_id']=='UNSET' and 'table_id' not in text
assert list(dimensions)==['dpi','height','width'] and set(word)=={'text','confidence','start_index'}
pairs={'AWS Textract':'82.3','Azure Doc Intel':'74.5','Gemini 3.1 Pro Preview':'70.0',
       'GPT 5.5 Pro':'66.4','Databricks':'65.7'}
mean=sum(map(Decimal,pairs.values()))/len(pairs)
assert mean==Decimal('71.78')
out={'scope':'Python schema AST and arithmetic on five manually read labels; no OCR request or predictions.',
     'request_defaults':{k:request[k] for k in ['include_blocks','confidence_scores_granularity','extract_header','extract_footer']},
     'page_optional':{k:page[k] for k in ['blocks','confidence_scores','header','footer']},
     'block_scores':list(confidence),'word_score_fields':list(word),'bounding_box_fields':corners,
     'page_dimensions':list(dimensions),'displayed_pairwise_win_percent':pairs,
     'unweighted_mean_of_printed_win_percent':str(mean)}
(HERE/'schema-check.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
print(out)
