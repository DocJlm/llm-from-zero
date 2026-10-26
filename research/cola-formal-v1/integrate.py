from pathlib import Path
import hashlib,json,re,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
C=R/'research/cola-companion-v1/candidates'
mapping={'model-seed-continuous.md':'docs/zh-cn/models/seed-continuous.md','paper-cola.md':'docs/zh-cn/papers/cola.md'}
for source,target in mapping.items():
    text=(C/source).read_text('utf-8');assert not (R/target).exists()
    if source.startswith('paper'):
        anchor='实际语言困惑度还要明确按多少token归一化。'
        assert text.count(anchor)==1;text=text.replace(anchor,'<ColaProbabilityLab />\n\n'+anchor)
        anchor='已核公开批量入口按整个块停止，'
        assert text.count(anchor)==1;text=text.replace(anchor,'<ColaBlockLab />\n\n'+anchor)
        text=text.replace('"kind":"paper",','"kind":"paper", "code":"labs/52-diffusion-language/cola-companion-v1",',1)
        anchor='## 8. 六个可完整算出的练习'
        addition='''下载[Cola连续latent伴随包](/labs/cola/cola-companion-v1.zip)，解压后用Python3.10+运行：

```bash
python -B run.py --output my-run
python -B verify_saved.py my-run
python -B checks.py
```

只使用标准库，已有输出目录会被拒绝。包内有概率与流程程序、独立验证器、原始输入、来源许可和CPU至多GPU完整设计；它是Lab52的独立伴随目录。默认例子返回5项、记录17次调用；完整题册8题中3题正确、4题有合法唯一答案，同时报告覆盖率与两种分母。解析数值用容差复核，输入与源码按字节摘要核验。

'''
        assert text.count(anchor)==1;text=text.replace(anchor,addition+anchor)
    else:
        anchor='## 8. 六个判断题，把对象和单位对齐'
        addition='想直接改变q或逐步查看每块调用，可打开[Cola带读的交互与配套实验](/zh-cn/papers/cola#_2-重建很好-为什么估计的困惑度仍可能很差)。先完成能手算的CPU例子，再按包内设计开展小模型或多GPU研究。\n\n'
        assert text.count(anchor)==1;text=text.replace(anchor,addition+anchor)
    (R/target).write_text(text,encoding='utf-8',newline='\n')

relations={
 'docs/zh-cn/models/seed-code.md':['model-seed-continuous','paper-cola'],
 'docs/zh-cn/papers/stable-diffcoder.md':['model-seed-continuous','paper-cola'],
 'docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md':['model-seed-continuous','paper-cola'],
 'docs/zh-cn/course/13-inference-deployment/kv-cache.md':['paper-cola']}
for rel,extra in relations.items():
    raw=(R/rel).read_bytes();assert raw==(D/'before'/rel).read_bytes()
    text=raw.decode('utf-8');match=re.search(r'"related"\s*:\s*\[([^\]]*)\]',text);assert match
    current=json.loads('['+match.group(1)+']');assert not set(current)&set(extra)
    # Change only this JSON value; keep existing prose and line endings byte-identical.
    text=text[:match.start(1)]+match.group(1)+', '+', '.join(json.dumps(x) for x in extra)+text[match.end(1):]
    (R/rel).write_bytes(text.encode('utf-8'))
index=R/'docs/.vitepress/theme/index.js';raw=index.read_bytes()
needle=b"    app.component('StableCacheLab', defineAsyncComponent(() => import('./components/StableCacheLab.vue')))"
assert raw.count(needle)==1
nl=b'\r\n' if b'\r\n' in raw else b'\n'
addition=nl.join([b"    app.component('ColaProbabilityLab', defineAsyncComponent(() => import('./components/ColaProbabilityLab.vue')))",
 b"    app.component('ColaBlockLab', defineAsyncComponent(() => import('./components/ColaBlockLab.vue')))"])
index.write_bytes(raw.replace(needle,needle+nl+addition))
src=R/'research/cola-companion-v1/package-v2/cola-companion-v1.zip'
dst=R/'docs/public/labs/cola/cola-companion-v1.zip';dst.parent.mkdir(parents=True,exist_ok=True);assert not dst.exists();shutil.copyfile(src,dst)
assert hashlib.sha256(dst.read_bytes()).hexdigest()=='51451bf2e46d1fdf74983ac202ace509dbc771382abbf7f11395761d5d734474'
print('Integrated two pages, two async widgets, seven related links and unchanged twelve-member archive.')
