"""Build the two Lab44 lessons and exercise all seven recorded stacks."""
from pathlib import Path
from part09_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(),[905,906],{906:'hybrid-paths'},[
        'docs/.vitepress/theme/components/HybridPaths.vue',
        'docs/.vitepress/theme/data/hybrid-paths.json',
        'docs/.vitepress/theme/utils/hybrid-paths.mjs',
        'tests/hybrid-paths.test.mjs',
    ],208,4)
