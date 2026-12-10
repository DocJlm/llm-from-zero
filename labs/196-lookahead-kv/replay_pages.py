"""Trace reads from a temporary file and compare two idealized issue times for each read batch."""
import argparse
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryFile

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "research/reading/minimax-m4-pages-20261211.py"
spec = spec_from_file_location("minimax_page_reference", SOURCE)
cache = module_from_spec(spec)
spec.loader.exec_module(cache)


class ReadLog:
    def __init__(self, handle):
        self.handle = handle
        self.calls = []

    def seek(self, offset):
        return self.handle.seek(offset)

    def read(self, count):
        offset = self.handle.tell()
        data = self.handle.read(count)
        self.calls.append((offset, len(data)))
        return data


def timeline(misses, window):
    # Counts are artificial ticks. The attention consumer waits for the entire batch.
    transfer = 3 + 2 * misses if misses else 0
    early_finish = max(window, transfer)
    late_finish = window + transfer
    return dict(transfer=transfer, early_ready=early_finish, late_ready=late_finish,
                early_wait=early_finish-window, late_wait=late_finish-window)


def experiment():
    random = Random(20261211)
    pages = [random.randbytes(cache.BLOCK) for _ in range(4)]
    golden = [cache.reduce_values([pages[k] for k in pair], cache.queries(i))
              for i, pair in enumerate(cache.TRACE)]
    runs = []
    with TemporaryFile() as backing:
        for data in pages:
            backing.write(data)
        for capacity in (2, 3, 4):
            log = ReadLog(backing)
            observed = cache.replay(log, pages, capacity, golden)
            before = []
            rows = []
            expected_io = []
            for step in observed["steps"]:
                requested = list(step["wanted"])
                misses = [k for k in requested if k not in before]
                hits = [k for k in requested if k in before]
                # Assemble the new order independently: retained unrequested pages, then both requested pages.
                retained = [k for k in before if k not in requested]
                spare = capacity-len(requested)
                after = retained[-spare:] + requested if spare else requested
                assert misses == step["misses"] and after == step["resident"]
                expected_io.extend((k*cache.BLOCK, cache.BLOCK) for k in misses)
                rows.append(dict(before=before, requested=requested, hits=hits, misses=misses, after=after,
                                 cumulative_bytes=len(expected_io)*cache.BLOCK,
                                 clocks={str(w):timeline(len(misses),w) for w in (0,4,8)}))
                before = after
            assert log.calls == expected_io
            assert sum(length for _,length in log.calls) == observed["read_bytes"]
            runs.append(dict(capacity=capacity, calls=log.calls, bytes=observed["read_bytes"], steps=rows,
                             total_wait={str(w):sum(r["clocks"][str(w)]["early_wait"] for r in rows) for w in (0,4,8)}))
    return dict(block_bytes=cache.BLOCK, input_bytes=len(pages)*cache.BLOCK, value_width=len(golden[0]),
                runs=runs, thresholds={str(t):dict(ssd=cache.best(cache.SSD,t),janus=cache.best(cache.JANUS,t))
                                       for t in (20,25)})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled.")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json",action="store_true",help="Write the complete trace to standard output")
    args=parser.parse_args()
    result=experiment()
    if args.json:
        print(json.dumps(result,indent=2))
    else:
        for row in result["runs"]:
            print(f'{row["capacity"]} slots: {len(row["calls"])} reads, {row["bytes"]} bytes; '
                  f'early waits at windows 0/4/8: {list(row["total_wait"].values())}')
