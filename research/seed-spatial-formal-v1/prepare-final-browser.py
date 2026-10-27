from pathlib import Path

D = Path(__file__).resolve().parent

def variant(source, target, replacements):
    text = (D / source).read_text(encoding='utf8')
    for before, after in replacements:
        assert before in text, (source, before)
        text = text.replace(before, after)
    with (D / target).open('x', encoding='utf8', newline='\n') as f:
        f.write(text)

variant('start-preview.ps1', 'start-preview-v2.ps1', [
    ('build-v1.status.json', 'build-v2.status.json'),
    ('preview.stdout.log', 'preview-v2.stdout.log'),
    ('preview.stderr.log', 'preview-v2.stderr.log'),
    ('preview-process.json', 'preview-process-v2.json'),
])
variant('close-preview.ps1', 'close-preview-v2.ps1', [
    ('preview-process.json', 'preview-process-v2.json'),
    ('preview-closure.json', 'preview-closure-v2.json'),
])
for index in range(4):
    variant(f'browser-layout-{index}.js', f'browser-layout-{index}-final.js', [
        ('formal-v1/layout/', 'formal-v1/layout-final/'),
    ])
variant('browser-visual.js', 'browser-visual-final.js', [
    ('formal-v1/visual/', 'formal-v1/visual-final/'),
])
variant('browser-reader.js', 'browser-reader-final.js', [
    ('downloaded-seed-spatial-v2.zip', 'downloaded-seed-spatial-v3.zip'),
    ('sidebar-390-v2.png', 'sidebar-390-v3.png'),
])
variant('check-download.py', 'check-download-v2.py', [
    ('downloaded-seed-spatial-v2.zip', 'downloaded-seed-spatial-v3.zip'),
    ('download-check.json', 'download-check-v2.json'),
])
print('Prepared versioned production browser and download checks.')
