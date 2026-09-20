"""Import the approved upstream reading UI with a pinned provenance record."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
upstream = root / '.references/datawhalechina/easy-vibe'
manifest = json.loads((root / 'research/manifests/datawhalechina--easy-vibe.json').read_text(encoding='utf-8'))
paths = [
    'components/ChapterIntroduction.vue', 'components/ReadingProgress.vue',
    'composables/useI18n.js', 'locales/chapter-introduction/index.js',
    'utils/readingBookmark.js', 'style.css',
]
records = []
for path in paths:
    source = upstream / 'docs/.vitepress/theme' / path
    destination = root / 'docs/.vitepress/theme' / ('upstream.css' if path == 'style.css' else path)
    if destination.exists():
        raise SystemExit(f'Refusing to overwrite an existing import: {destination}')
    content = source.read_bytes()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(content)
    records.append({'source': f'docs/.vitepress/theme/{path}', 'destination': destination.relative_to(root).as_posix(), 'original_sha256': hashlib.sha256(content).hexdigest()})
(root / 'research/easy-vibe-import.json').write_text(json.dumps({
    'repository': 'https://github.com/datawhalechina/easy-vibe',
    'commit': manifest['commit'], 'license': 'CC-BY-NC-SA-4.0', 'files': records,
    'modification_policy': 'Adapted files retain attribution through THIRD_PARTY_NOTICES.md; compare with this pinned snapshot.'
}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'Imported {len(records)} reading UI files from {manifest["commit"]}')
