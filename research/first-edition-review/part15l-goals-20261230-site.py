"""Exercise 1512 in isolation with the book renderer and pinned reader packages."""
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
        site.preview(Path(__file__).resolve(),[1512],{1512:'study recovery-choice'},[
            'docs/.vitepress/theme/utils/recovery-choice.mjs',
            'docs/.vitepress/theme/components/RecoveryChoice.vue',
            'tests/recovery-choice.test.mjs',
            'docs/.vitepress/theme/data/recovery-choice.json',
            'docs/.vitepress/theme/components/TaskRecoveryRecord.vue',
            'docs/.vitepress/theme/components/MessageVisibility.vue',
            'research/first-edition-review/part15-recovery-traces.json',
            'research/first-edition-review/message-visibility-20261228.json',
            'research/first-edition-review/part15-control-replay-20261230.py',
            'research/first-edition-review/part15-control-replay-20261230-94.json',
            'research/first-edition-review/part15l-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
            'docs/.vitepress/theme/components/MermaidDiagram.vue',
            'docs/.vitepress/theme/utils/mermaidRenderer.js',
            'docs/.vitepress/mermaid-fence.mjs',
        ],408,8)
