"""Exercise 1513 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十五编')
    entry=site.ENTRY.split('export default')[0]+"""import {defineAsyncComponent} from 'vue'
export default {extends:DefaultTheme,enhanceApp({app}){
  app.component('MermaidDiagram',defineAsyncComponent(()=>import('../../../docs/.vitepress/theme/components/MermaidDiagram.vue')))
}}
"""
    with patch.object(site.http,'PORT',site.http.PORT+15),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1513],{1513:'study scope-matrix'},[
            'docs/.vitepress/theme/utils/scope-matrix.mjs',
            'docs/.vitepress/theme/components/ScopeMatrix.vue',
            'tests/scope-matrix.test.mjs',
            'docs/.vitepress/theme/data/scope-matrix.json',
            'research/first-edition-review/part15-control-replay-20261230-95-v1.json',
            'research/first-edition-review/part15-control-replay-20261230-check.py',
            'research/first-edition-review/part15m-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
            'docs/.vitepress/theme/components/MermaidDiagram.vue',
            'docs/.vitepress/theme/utils/mermaidRenderer.js',
            'docs/.vitepress/mermaid-fence.mjs',
        ],520,8)
