"""Bounded visual check of the two amended passages on the existing book preview."""
import json
from pathlib import Path
import importlib.util

spec = importlib.util.spec_from_file_location('review_browser', Path(__file__).with_name('browser-delivery-driver.py'))
d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
d.OUT = Path('research/application-review-fixes-v1/book-browser')
d.SESSION = 'application-review15'
base = 'http://127.0.0.1:4295/llm-from-zero/zh-cn/course/15-applications/'
d.URL = base+'limited-tools'
results = []
try:
    d.start()
    for slug, needle in [('limited-tools', '从距离0起'), ('task-state-and-memory', '时间也单独限制')]:
        if slug != 'limited-tools':
            d.call(slug+'-open', ['open', base+slug]); d.call(slug+'-load', ['wait', '--load', 'networkidle'])
        d.snapshot(slug+'-snapshot')
        for label, width, height in [('desktop', 1440, 1000), ('mobile', 390, 844)]:
            d.call(slug+'-'+label+'-viewport', ['set', 'viewport', str(width), str(height)])
            value = d.evaluate(slug+'-'+label+'-passage', '''(() => {
              const p = [...document.querySelectorAll('.vp-doc p')].find(e => e.textContent.startsWith(NEEDLE));
              if (!p) throw Error('amended passage absent');
              p.scrollIntoView({block:'center'});
              const formulas = [...document.querySelectorAll('.katex')];
              return {passage:p.textContent,root:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,
                formulaCount:formulas.length,emptyFormulas:formulas.filter(x=>!x.getBoundingClientRect().width||!x.getBoundingClientRect().height).length,
                formula: [...document.querySelectorAll('annotation')].map(x=>x.textContent).find(x=>x.includes('u_t=')&&x.includes('w_t='))||null,
                overlay:!!document.querySelector('vite-error-overlay,.vite-error-overlay')};
            })()'''.replace('NEEDLE', json.dumps(needle, ensure_ascii=False)))
            assert value['root'] == value['scroll'] and not value['emptyFormulas'] and not value['overlay']
            if slug == 'limited-tools': assert '\\infty' in value['formula'] and '0.9÷3=0.3' in value['passage']
            else: assert '另外最多等待1秒' in value['passage'] and '硬实时' in value['passage']
            d.call(slug+'-'+label+'-screenshot', ['screenshot', str((d.OUT/(slug+'-'+label+'.png')).resolve())])
            results.append(dict(slug=slug, viewport=label, **value))
    errors = d.call('final-errors', ['errors']); console = d.call('final-console', ['console'])
    d.save('report.json', dict(passed=True, scope='two changed passages; two viewports; no repeat of unchanged whole chapter interactions',
                              observations=results, errors=errors, console=console))
finally:
    d.call('close', ['close'])
