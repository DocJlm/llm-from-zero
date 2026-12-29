"""Load the lesson's referenced public figures into the local VitePress fixture."""
import json
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

SELF=Path(__file__).resolve()
FIGURES=r"""
import fs from 'node:fs'
import path from 'node:path'
const stageFigures = {
  name:'lesson-figures',
  configResolved(config) {
    const root = path.resolve(config.publicDir)
    if (!/^study10-[a-z0-9_-]+$/i.test(path.basename(path.dirname(root))) ||
        path.dirname(path.dirname(root)) !== process.cwd() || path.basename(root) !== 'public')
      throw Error('Expected a temporary lesson preview')
    for (const asset of __FIGURES__) {
      const target = path.join(root,asset)
      fs.mkdirSync(path.dirname(target),{recursive:true})
      fs.copyFileSync(path.join(process.cwd(),'docs/public',asset),target)
    }
  }
}
"""


def preview(source,number,widget,inputs,figures,states,shots):
    assets=[]
    for path in figures:
        assert path.startswith('docs/public/images/training-systems/') and path.endswith('.svg')
        assert '..' not in path and (site.ROOT/path).is_file()
        assets.append(path.removeprefix('docs/public/'))
    config=site.CONFIG.replace('第十编','第十二编')
    if assets:
        config=FIGURES.replace('__FIGURES__',json.dumps(assets))+config.replace('vite:{','vite:{plugins:[stageFigures],')
    with patch.object(site.http,'PORT',site.http.PORT+12),patch.object(site,'CONFIG',config):
        site.preview(source,[number],{number:widget},inputs+figures+[SELF.relative_to(site.ROOT).as_posix()],states,shots)
