"""Test-only process death at the actual Store transaction boundary."""
import argparse
from contextlib import contextmanager
import os
from common_v1 import checked_imports, read


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--request", required=True)
    parser.add_argument("--phase", choices=["before_commit", "after_commit"], required=True)
    args = parser.parse_args()
    checked_imports()
    from workspace_asr_v1 import ASRWorkspace
    with ASRWorkspace(args.workspace, writable=True) as app:
        real = app.store.transaction

        @contextmanager
        def injected():
            with real() as connection:
                yield connection
                if args.phase == "before_commit":
                    os._exit(73)
            if args.phase == "after_commit":
                os._exit(74)

        app.store.transaction = injected
        app.save_note(**read(args.request))
    raise RuntimeError("fault did not execute")
