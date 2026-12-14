"""Match frozen repository paths in links to the moving Hello-Agents main branch."""
from contextlib import contextmanager
from pathlib import Path
import re
from urllib.parse import unquote,urlsplit

import systems_media_evidence as media

REPO = 'datawhalechina/hello-agents'
PREFIX = '/datawhalechina/Hello-Agents/main/'
ARCHIVE = media.tree(REPO)[1]
LOCAL = media.anchors


def anchors(raw, path, target):
    yield from LOCAL(raw,path,target)
    if path.endswith('.ipynb'):
        return
    for i,line in enumerate(raw.decode('utf-8-sig').splitlines(),1):
        for link in re.findall(r"""<img\b[^>]*?\bsrc=["']([^"']+)["']""",line,re.I):
            u = urlsplit(link)
            if u.netloc!='raw.githubusercontent.com' or u.scheme!='https':
                continue
            if u.path[:len(PREFIX)].casefold()!=PREFIX.casefold():
                continue
            if unquote(u.path[len(PREFIX):])==target:
                assert target in ARCHIVE
                yield dict(path=path,cell=None,line=i,ref='main',scope='path_only_not_live_content')


@contextmanager
def linked():
    assert media.anchors is LOCAL
    try:
        media.anchors = anchors
        yield
    finally:
        media.anchors = LOCAL


def provenance(module):
    return media.digest(Path(module.__file__).read_bytes())
