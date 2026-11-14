"""Fetch only pinned tokenizer/template files, checking SHA-256 before replacing a file."""
import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

from run import SOURCES


def prepare(root):
    for version, source in SOURCES.items():
        folder = root/version
        folder.mkdir(parents=True,exist_ok=True)
        for name, expected in source['files'].items():
            dest = folder/name
            if dest.is_file() and sha256(dest.read_bytes()).hexdigest()==expected:
                continue
            url = f"https://huggingface.co/{source['repository']}/resolve/{source['revision']}/{name}"
            with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-lab176'}),timeout=60) as response:
                data = response.read()
            if sha256(data).hexdigest()!=expected:
                raise ValueError(f'Hash mismatch for {version}/{name}')
            with NamedTemporaryFile(dir=folder,delete=False) as stream:
                temp = Path(stream.name)
                stream.write(data)
            try:
                temp.replace(dest)
            finally:
                temp.unlink(missing_ok=True)
        print(f'Verified {version}: {len(source["files"])} files')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources',required=True,type=Path)
    prepare(parser.parse_args().sources)
