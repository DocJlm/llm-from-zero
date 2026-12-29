"""Exercise 1511 in isolation with the book renderer and pinned reader packages."""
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
        site.preview(Path(__file__).resolve(),[1511],{1511:'study control-ledger'},[
            'docs/.vitepress/theme/utils/control-ledger.mjs',
            'docs/.vitepress/theme/components/ControlLedger.vue',
            'tests/control-ledger.test.mjs',
            'docs/.vitepress/theme/data/control-ledger.json',
            'research/first-edition-review/part15-control-replay-20261230.py',
            'research/first-edition-review/part15-control-replay-20261230-93.json',
            'research/first-edition-review/part15k-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
            'docs/.vitepress/theme/components/MermaidDiagram.vue',
            'docs/.vitepress/theme/utils/mermaidRenderer.js',
            'docs/.vitepress/mermaid-fence.mjs',
        ],184,4)
