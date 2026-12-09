"""Rebuild two Pythia-70M file sizes offline, optionally reading one local file header."""
import argparse
import json
from math import prod
from pathlib import Path

from count_model import Architecture, describe


def worked_examples():
    # The two pinned files use different precision and buffer layouts.
    n = describe(Architecture())["total_parameters"]
    masks = 6 * prod([1, 1, 2048, 2048])
    frequencies = 6 * prod([8])
    scalars = 6 * prod([])  # Each zero-dimensional tensor holds one number.
    return {
        "a39f36b1": dict(elements=n + masks + frequencies + scalars,
                         payload=2 * (n + frequencies + scalars) + masks, header=10672,
                         scalars=scalars),
        "de3e4e2d": dict(elements=n, payload=4 * n, header=8680, scalars=0),
    }


def inspect_header(path):
    """A small exercise for the three dtypes in these files, not a general format validator."""
    with path.open("rb") as stream:
        size = int.from_bytes(stream.read(8), "little")
        if not 2 <= size <= min(1_000_000, path.stat().st_size - 8):
            raise ValueError("Unexpected header size for this exercise")
        header = json.loads(stream.read(size))
    header.pop("__metadata__", None)
    elements = payload = scalars = 0
    for entry in sorted(header.values(), key=lambda e: e["data_offsets"][0]):
        shape = entry["shape"]
        if not isinstance(shape, list) or any(type(d) is not int or d < 0 for d in shape):
            raise ValueError("Invalid shape")
        count = prod(shape)
        width = {"F16": 2, "F32": 4, "U8": 1}[entry["dtype"]]
        start, end = entry["data_offsets"]
        if start != payload or end - start != count * width:
            raise ValueError("Unexpected byte offsets")
        elements += count
        payload = end
        scalars += int(shape == [])
    if size + 8 + payload != path.stat().st_size:
        raise ValueError("Unexpected file size")
    return dict(elements=elements, payload=payload, header=size+8, scalars=scalars)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?")
    args = parser.parse_args()
    examples = {"local": inspect_header(args.file)} if args.file else worked_examples()
    print("revision  elements  scalars  payload_bytes  header_bytes  file_bytes")
    for name, item in examples.items():
        print(name, item["elements"], item["scalars"], item["payload"], item["header"],
              item["header"] + item["payload"])
