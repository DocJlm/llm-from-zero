"""Exercise 1618 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十六编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1618],{1618:'evidence-transcript'},[
            'docs/.vitepress/theme/utils/evidence-notebook.mjs',
            'docs/.vitepress/theme/components/EvidenceNotebookLab.vue',
            'tests/evidence-notebook.test.mjs',
            'docs/.vitepress/theme/components/EvidenceTranscript.vue',
            'docs/.vitepress/theme/data/evidence-asr.json',
            'docs/.vitepress/theme/data/evidence-notebook-examples.json',
            'research/first-edition-review/part16-evidence-replay-20261230.py',
            'research/first-edition-review/part16-evidence-replay-20261230.json',
            'research/first-edition-review/part16_public.py',
            'research/first-edition-review/part16r-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],220,4)
