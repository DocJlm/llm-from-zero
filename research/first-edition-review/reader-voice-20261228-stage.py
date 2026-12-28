"""Own both temporary repositories until the independent receiver finishes. No publication."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys
import time
from part17_reader_zip import HERE, ROOT, digest, read, write

SELF = Path(__file__).resolve()
PIN = 'e99be2bb45bc355f2c3340cf61ec2fbb9b244d2e'
p = import_module('reader-pairs-20261228-project')
s, b, git = p.stage, p.b, p.git
receipt = HERE/'reader-pairs-20261228.json'
prior = read(receipt)['build']
BASE, START = p.PIN, prior['source']
verification = HERE/'reader-voice-20261228.json'


def baseline(root, logs, old):
    assert prior['driver'] == digest(Path(p.__file__)) and prior['owner'] == digest(Path(s.__file__))
    assert prior['private'] == BASE and prior['projection']['source'] == START
    assert prior['tests'] == 854 and prior['failedTests'] == 0 and not prior['uploaded']
    s.baseline(root, logs, old)
    current, names, previous = p.extend(root, logs)
    assert previous == prior['projection']
    assert p.compare(root, current, START) == prior['difference']
    (logs/'baseline.json').rename(logs/'pairs-baseline.json')
    write(logs/'baseline.json', sorted(names))
    print('checked previous reader', START, previous['commits'], len(names), flush=True)


def main(source, packs, old):
    assert not verification.exists() and git(ROOT,'rev-parse','HEAD').decode().strip() == PIN
    assert shutil.disk_usage(packs).free > 18_000_000_000
    with TemporaryDirectory(dir=packs, prefix='voice-') as where:
        logs = Path(where)
        print(logs.name, flush=True)
        hashes = b.checksums(source,packs,old)
        assert hashes == prior['packs']
        with b.repo.isolated(source,packs) as (root,assembly,inventory):
            assert inventory == b.repo.reachable(root,assembly['tip'])
            print(root.name, len(inventory), flush=True)
            baseline(root,logs,old)
            config = dict(private=PIN, base=START, root=root.name, owner=digest(SELF),
                          prior=digest(receipt), packs=hashes, names=digest(logs/'baseline.json'), old=old.name)
            write(logs/'preparing.json',config)
            (logs/'preparing.json').replace(logs/'ready.json')
            deadline = time.monotonic()+10800
            while not (logs/'verified.json').exists():
                if (logs/'abort.json').exists() or time.monotonic()>deadline:
                    raise RuntimeError('Independent reader verification unfinished')
                time.sleep(3)
            result = read(logs/'verified.json')
            build = result['build']
            assert not result['uploaded'] and build['owner'] == config['owner'] == digest(SELF)
            assert build['private'] == PIN and build['projection']['base'] == START
            assert build['tests'] == 872 and build['failedTests'] == 0 and build['publishing'] == 28
            assert build['transport']['local_http_responses'] == 30
            assert build['manifest'] == result['pages']['manifest']
            assert result['pages']['headings'] == 560 and result['pages']['transport']
            assert build['source'] == result['pages']['source']
            assert build['projection']['strict'] and build['projection']['independent']
            assert not git(root,'remote')
            reader = logs/'reader'
            p.prev.verify(reader,build['source'])
            assert not git(reader,'remote')
    assert not logs.exists() and not root.exists() and not verification.exists()
    assert git(ROOT,'rev-parse','HEAD').decode().strip() == PIN
    write(verification,dict(result,temporaryRemoved=True))
    print('released',build['source'],flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    b.repo.last.shell()
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
