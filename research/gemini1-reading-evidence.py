"""Small independent checks of a report's units/examples, never calls Gemini."""
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, urlencode
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
pdf=ROOT/'.references/google-primary/gemini/gemini-1/2312.11805v5/report.pdf'
assert hashlib.sha256(pdf.read_bytes()).hexdigest()=='8ca95b27851b09c335fa2abe9b84cec5848195a5914eec7fb0b635ba2d8fe4fe'
a,b=Decimal(500),Decimal(400)
years=[]
for year in range(2018,2025):
    years.append({'year':year,'A_exact_million':str(a),'B_exact_million':str(b),'difference_exact_million':str(a-b)})
    a*=Decimal('1.05');b*=Decimal('1.06')
assert Decimal(years[3]['A_exact_million'])==Decimal('578.8125')
assert Decimal(years[3]['B_exact_million'])==Decimal('476.4064')
assert Decimal(years[-1]['difference_exact_million']) < Decimal(years[-2]['difference_exact_million'])
query='a&b#c'
raw='https://www.google.com/search?q=opossum+'+query
encoded='https://www.google.com/search?'+urlencode({'q':'opossum '+query})
raw_parts=urlsplit(raw);encoded_parts=urlsplit(encoded)
assert parse_qs(raw_parts.query)['q'][0] != 'opossum '+query
assert parse_qs(encoded_parts.query)['q'][0] == 'opossum '+query
record={'date':'2026-09-20','source_pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),
        'factual_error_drop_percentage_points':6.7-3.8,
        'factual_error_relative_drop':1-3.8/6.7,
        'AIS_gain_percentage_points':60-40.2,'AIS_relative_gain':60/40.2-1,
        'Nano_weight_payload_4bit_GiB':{'1.8B':1.8e9*.5/2**30,'3.25B':3.25e9*.5/2**30},
        'factory_arithmetic':years,
        'literal_query_counterexample':{'input':query,'raw_parsed_q':parse_qs(raw_parts.query)['q'][0],
            'raw_fragment':raw_parts.fragment,'encoded_parsed_q':parse_qs(encoded_parts.query)['q'][0]},
        'scope':'Decimal/stdlib arithmetic and local URL parsing only. No report code execution, external page, API, model or performance measurement.'}
(ROOT/'research/reading/gemini1-reading-evidence.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(record,ensure_ascii=False,indent=2))
