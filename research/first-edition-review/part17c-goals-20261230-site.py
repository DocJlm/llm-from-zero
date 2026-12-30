"""Exercise 1703 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十七编')
    with patch.object(site.http,'PORT',site.http.PORT+17),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1703],{1703:'rt-current'},[
            'docs/.vitepress/theme/utils/replication-target.mjs',
            'docs/.vitepress/theme/components/ReplicationTargetLab.vue',
            'labs/117-replication-target/replicate_v1.py',
            'labs/117-replication-target/inspect_rows.py',
            'labs/117-replication-target/fetch_source_v1.py',
            'labs/117-replication-target/test_contract_v1.py',
            'labs/117-replication-target/protocol-v1.json',
            'labs/117-replication-target/probe-null-direction.json',
            'labs/117-replication-target/fixture-v1.json',
            'labs/117-replication-target/oracle_v1.py',
            'docs/.vitepress/theme/data/replication-null-direction.json',
            'docs/.vitepress/theme/data/replication-target-examples.json',
            'tests/support/sparse-inputs.mjs',
            'research/first-edition-review/part17-lab117/challenge.json',
            'tests/replication-target.test.mjs',
            'research/first-edition-review/part17c-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],220,4)
