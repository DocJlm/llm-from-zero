"""Exercise 1514 in isolation with the book renderer and pinned reader packages."""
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
        site.preview(Path(__file__).resolve(),[1514],{1514:'study attempt-inspector'},[
            'docs/.vitepress/theme/utils/attempt-inspector.mjs',
            'docs/.vitepress/theme/components/AttemptInspector.vue',
            'tests/attempt-inspector.test.mjs',
            'docs/.vitepress/theme/data/attempt-inspector.json',
            'research/first-edition-review/part15-assistant-v9-20261230.py',
            'research/first-edition-review/part15-assistant-v9-20261230.json',
            'research/first-edition-review/part15-assistant-web-v9-20261230.py',
            'research/first-edition-review/part15-assistant-web-v9-20261230.json',
            'research/first-edition-review/part15-delivery-fixtures-20261230.py',
            'research/first-edition-review/part15-delivery-fixtures-20261230.json',
            'research/first-edition-review/part15-assistant-web-v9-20261230.cjs',
            'research/first-edition-review/part15-delivery-fixtures-20261230-run.py',
            'research/first-edition-review/part15n-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
            'docs/.vitepress/theme/components/MermaidDiagram.vue',
            'docs/.vitepress/theme/utils/mermaidRenderer.js',
            'docs/.vitepress/mermaid-fence.mjs',
        ],96,8)
