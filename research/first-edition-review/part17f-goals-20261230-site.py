"""Exercise 1706 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十七编')
    with patch.object(site.http,'PORT',site.http.PORT+17),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1706],{1706:'rr-devices'},[
            'docs/.vitepress/theme/utils/research-records.mjs',
            'docs/.vitepress/theme/components/ResearchRecordsLab.vue',
            'docs/.vitepress/theme/components/RecordEvidence.vue',
            'docs/.vitepress/theme/utils/record-evidence.mjs',
            'labs/120-research-records/record_packet_v1.py',
            'labs/120-research-records/check_packet.py',
            'labs/120-research-records/exercise_packets.py',
            'labs/120-research-records/test_record_packet_v1.py',
            'labs/120-research-records/vary_release.py',
            'docs/.vitepress/theme/data/record-evidence.json',
            'docs/.vitepress/theme/data/research-records-examples.json',
            'labs/120-research-records/author-resources-v1.json',
            'labs/120-research-records/record-spec-v1.json',
            'research/first-edition-review/part17-lab120-audit.json',
            'research/first-edition-review/part17-lab120-offline.json',
            'tests/research-records.test.mjs',
            'tests/record-evidence.test.mjs',
            'tests/support/sparse-inputs.mjs',
            'research/first-edition-review/part17f-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],320,4)
