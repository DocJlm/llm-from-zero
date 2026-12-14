"""Use a second local cache for large fixed media; keep the ledgers in the project."""
from contextlib import contextmanager
from pathlib import Path
import os

import systems_media_evidence as media


def cache_root():
    base = Path(os.environ.get('LOCALAPPDATA', Path.home()/'.cache'))
    return (base/'llm-from-zero').resolve()


@contextmanager
def detached():
    # Only local() consults ROOT at call time. Manifests and ledgers stay in place.
    project = media.ROOT
    assert project == media.D.parents[1]
    try:
        media.ROOT = cache_root()
        yield media.ROOT
    finally:
        media.ROOT = project


def mirror_sources(records):
    for row in records:
        raw = media.verified(row)
        with detached() as root:
            dest = media.local(row)
            assert dest.is_relative_to((root/'.references').resolve())
            if not dest.exists():
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as f:
                    f.write(raw)
            assert media.verified(row) == raw
