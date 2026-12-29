"""Build the two Lab49 lessons and verify the inputs and scores on both packed rows."""
from pathlib import Path
from part09_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(),[907,908],{908:'future-tokens'},[
        'docs/.vitepress/theme/components/FutureTokens.vue',
        'docs/.vitepress/theme/data/future-tokens.json',
        'docs/.vitepress/theme/utils/future-tokens.mjs',
        'tests/future-tokens.test.mjs',
    ],392,4)
