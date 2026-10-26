"""Point the current checkpoint to numeric-tolerant v2; retain v1 evidence."""
from pathlib import Path
import copy, hashlib, json, shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
P=R/'labs/52-diffusion-language/cola-companion-v1'
files=['research/cola-companion-acceptance-v1.json', 'research/cola-companion-v1/production-summary.json',
       'research/cola-companion-v1/adoption-next.md','research/reading/cola-companion-v1.md']
for rel in files:
    dst=D/'before-portability'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,dst)
def read(p):return json.loads(p.read_bytes())
def write(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
def record(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
pack=read(D/'package-v2/package-check.json');assert pack['passed']
write(D/'lab-source-lock.json',{'files':[record(p) for p in sorted(P.iterdir()) if p.is_file()]})
summary=read(D/'production-summary.json')
summary.update({'canonical_package_record':'research/cola-companion-v1/package-v2/package-check.json',
                'canonical_archive':'research/cola-companion-v1/package-v2/cola-companion-v1.zip',
                'numeric_reference_tolerance':1e-11,'additional_numeric_tolerance_cases':2,
                'cross_platform_runtime_execution':False})
write(D/'production-summary.json',summary)
accept=read(R/'research/cola-companion-acceptance-v1.json');accept['summary']=summary;accept['package']=pack
accept['canonical_archive']=summary['canonical_archive']
accept['revision_note']='Initial source/output/archive preserved. v2 compares analytic numbers with tolerance and checks exact schema and nonnumeric fields; current platform output still byte-identical. No other OS runtime claimed.'
write(R/'research/cola-companion-acceptance-v1.json',accept)
path=D/'adoption-next.md';text=path.read_text('utf-8')
text=text.replace('原包SHA与大小见`package-check.json`','当前包SHA与大小见`package-v2/package-check.json`')
text+='\n当前采用`package-v2/cola-companion-v1.zip`（27454字节，SHA256 `51451bf2e46d1fdf74983ac202ace509dbc771382abbf7f11395761d5d734474`）。根目录旧ZIP与`source-v1/`为已保留初版；v2按1e−11比较解析数值，允许1e−12扰动并拒绝0.1篡改。该检查不是另一操作系统实测。源码/输入/包身份仍核字节摘要。\n'
path.write_text(text,encoding='utf-8',newline='\n')
path=R/'research/reading/cola-companion-v1.md';text=path.read_text('utf-8').replace('../cola-companion-v1/package-check.json','../cola-companion-v1/package-v2/package-check.json')
text+='\n最终自审修订：初版仅用解析JSON摘要验证数值，容易把平台数学库的末位差异当成失败。保留初版源码/包/结果后，v2携带原始JSON，数值按1e−11容差、结构/其他字段精确比较；新增1e−12扰动接受、0.1篡改拒绝两条件。当前平台仍6产物同字节，但未声称完成其他操作系统运行。正式下载须采用package-v2归档。\n'
path.write_text(text,encoding='utf-8',newline='\n')
write(D/'portability-correction.json',{'source_v1':'source-v1/','old_package':'cola-companion-v1.zip',
 'current_package':summary['canonical_archive'],'current_package_evidence':summary['canonical_package_record'],
 'numeric_tolerance':1e-11,'validation_conditions':pack['analytic_numeric_tolerance_cases'],
 'algorithm_and_default_report_unchanged':True,'new_neural_calls':0,'additional_full_reading_credit':0})
old=read(D/'reference-v1/report.json');new=read(D/'package-v2/reference-v1/report.json');assert old==new
assert (D/'reference-v1/analytic.json').read_bytes()==(D/'package-v2/reference-v1/analytic.json').read_bytes()
print('Current references amended to v2; default report and analytic output unchanged.')
