"""Exercise 1613 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十六编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1613],{1613:'vq-positions'},[
            'docs/.vitepress/theme/utils/vq-positions.mjs',
            'docs/.vitepress/theme/components/VQPositions.vue',
            'tests/vq-positions.test.mjs',
            'labs/109-latent-image-generation/b_vq_positions.py',
            'docs/.vitepress/theme/data/vq-positions.json',
            'research/first-edition-review/part16-latent-eval-20261230-check.py',
            'scripts/check-diffusion-images.py',
            'docs/.vitepress/theme/components/LatentImageLab.vue',
            'docs/.vitepress/theme/components/FirstStageReconstruction.vue',
            'docs/.vitepress/theme/components/DenoisingDiagnostics.vue',
            'docs/.vitepress/theme/components/DenoisingRepeats.vue',
            'docs/.vitepress/theme/components/ConditionalDDIMResults.vue',
            'docs/.vitepress/theme/components/DiffusionPreview.vue',
            'docs/.vitepress/theme/components/DDIMStepPairs.vue',
            'docs/.vitepress/theme/utils/latent-image.mjs',
            'docs/.vitepress/theme/utils/diffusion-previews.mjs',
            'docs/.vitepress/theme/data/latent-image-examples.json',
            'docs/.vitepress/theme/data/denoising-diagnostics.json',
            'research/first-edition-review/part16_public.py',
            'docs/.vitepress/diffusion-images.json',
            'docs/.vitepress/diffusion-scores.json',
            'research/first-edition-review/diffusion-pixels-20261227.json',
            'research/check-latent-image-answers-v1.py',
            'labs/109-latent-image-generation/b_models.py',
            'labs/109-latent-image-generation/b_saved_diagnostics.py',
            'labs/109-latent-image-generation/a_read_evidence.py',
            'labs/109-latent-image-generation/a-evidence-v1.json',
            'labs/109-latent-image-generation/B_SPEC_V1.md',
            'labs/109-latent-image-generation/b-layout-v1.json',
            'research/latent-image-answers-check-v1.json',
            'research/first-edition-review/part16-latent-replay-20261230.py',
            'research/first-edition-review/part16-latent-replay-20261230-gates.json',
            'research/first-edition-review/part16-latent-replay-20261230-first.json',
            'research/first-edition-review/part16-latent-replay-20261230-conditional.json',
            'research/first-edition-review/part16-latent-measures-20261230.py',
            'research/first-edition-review/part16-latent-measures-20261230-repeats.json',
            'research/first-edition-review/part16-latent-measures-20261230-steps.json',
            'research/first-edition-review/part16-latent-measures-20261230-sample.json',
            'research/first-edition-review/part16-latent-eval-20261230.py',
            'research/first-edition-review/part16-latent-eval-20261230-noise.json',
            'research/first-edition-review/part16m-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],4544,12)
