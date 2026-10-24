from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;p=R/'docs/zh-cn/papers/hunyuan-video.md'
old=(D/'paper-before-layout-fix.md').read_bytes()
a='$0.0189,0.3618,0.0108,0.6289$这一组系数';b='$a_1=0.0189$、$b_1=0.3618$、$a_2=0.0108$、$b_2=0.6289$这一组系数'
assert old.decode('utf8').count(a)==1
new=old.decode('utf8').replace(a,b).encode('utf8')
assert p.read_bytes() in [old,new]
p.write_bytes(new)
record={'reason':'At viewport 320 and reading font 22px, one unsplittable inline KaTeX coefficient tuple extended to x=355.34375. Split into four labeled inline equations, preserving values and meaning.', 'before_sha256':hashlib.sha256(old).hexdigest(),'after_sha256':hashlib.sha256(new).hexdigest(),'old':a,'new':b,'other_three_pages_narrow_probe_passed':True,'prior_failed_layout_record':'browser-layout-v1.log','no_global_styles_changed':True}
(D/'layout-fix.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(record)
