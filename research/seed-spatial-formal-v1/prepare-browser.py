from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;OLD=R/'research/seed-audio-formal-v1'
slugs=['models/seed-spatial','papers/seed3d-1','papers/seed3d-2','papers/depth-anything-3']
for i,slug in enumerate(slugs):
 s=(OLD/'browser-layout-0.js').read_text('utf8').replace('4228','4230').replace('seed-audio','seed-spatial').replace('seedAudio','seedSpatial')
 s=s.replace("const paths=['models/seed-spatial']","const paths=["+repr(slug)+"]")
 s=s.replace("if(['papers/seed-asr','papers/clasi','papers/seed-liveinterpret'].includes(slug))await page.locator('.seed-spatial-lab').waitFor();","if(slug==='papers/depth-anything-3'){await page.locator('[data-spatial-camera]').waitFor();await page.locator('[data-spatial-evaluation]').waitFor();await page.locator('[data-camera-advanced] summary').click();await page.locator('[data-spatial-evaluation] details summary').click();}")
 s=s.replace("const e=document.querySelector('.seed-spatial-lab');","const e=document.querySelector('[data-spatial-camera]');")
 (D/f'browser-layout-{i}.js').write_text(s,encoding='utf8',newline='\n')
s=(OLD/'browser-final.js').read_text('utf8').replace('4228','4230').replace('seed-audio','seed-spatial').replace('seedAudio','seedSpatial')
(D/'browser-final.js').write_text(s,encoding='utf8',newline='\n')
s=(OLD/'close-preview.ps1').read_text('utf8').replace('4228','4230').replace('Seed audio','Seed spatial')
(D/'close-preview.ps1').write_text(s,encoding='utf8',newline='\n')
s=(OLD/'check-download.py').read_text('utf8').replace('4228','4230').replace('seed-audio','seed-spatial')
s=s.replace('==16','==17').replace("'zip_members':16","'zip_members':17").replace("'manifest_members_checked':15","'manifest_members_checked':16")
(D/'check-download.py').write_text(s,encoding='utf8',newline='\n')
print('Prepared four layout/reading runs, runtime close checks and actual download verification.')
