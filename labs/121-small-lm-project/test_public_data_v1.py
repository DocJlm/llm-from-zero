from pathlib import Path
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import copy
import hashlib
import json
import tempfile
import threading
import unittest
import unicodedata
from public_data_v1 import acquire, convert, complete_prefix, download_file, read_lock, bucket, digest_file
from prepare_v1 import prepare
from verify_prepared_v1 import verify

HERE = Path(__file__).resolve().parent


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def fixture(root):
    root = Path(root)
    source = root/"source"
    source.mkdir()
    train = [f"Original engineering story {i}: a reader records the source before comparing an observation.".encode() for i in range(32)]
    train += ["Cafe\u0301\r\nTwo lines.".encode(), "Café\nTwo lines.".encode()]
    valid = [f"Original confirmation-format fixture {i}; this is not actual public corpus text.".encode() for i in range(6)]
    valid += [train[0]]
    lock = json.loads((HERE/"source-lock-v1.json").read_bytes())
    lock["repository"] = "local-original-format-fixture"
    lock["revision"] = "format-tests-v1"
    lock["planned_subset"]["train_file_complete_stories"] = len(train)
    lock["planned_subset"]["validation_file_complete_stories"] = len(valid)
    for kind, stories in [("train", train), ("valid", valid)]:
        raw = b"".join(story+b"\n<|endoftext|>\n" for story in stories)+b"incomplete tail, not selected"
        path = source/f"TinyStories-{kind}.txt"
        path.write_bytes(raw)
        entry = next(x for x in lock["files"] if x["filename"] == path.name)
        entry.update(bytes=len(raw), sha256_from_lfs_metadata=sha(raw))
    path = root/"lock.json"
    path.write_text(json.dumps(lock), encoding="utf-8")
    return path, source, train, valid, lock


@contextmanager
def server(responses):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            status, headers, body = responses[self.path]
            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, str(value))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, *args):
            pass
    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{http.server_port}"
    finally:
        http.shutdown()
        http.server_close()
        thread.join()


class PublicDataTests(unittest.TestCase):
    def test_full_source_to_independent_prepared_reconstruction(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            lock_path, source, train, valid, lock = fixture(root)
            imported = root/"imported"
            report = convert(lock_path, source, imported)
            self.assertEqual(report["selected_stories"], {"train": 34, "valid": 7})
            rows = [json.loads(x) for x in (imported/"records.jsonl").read_bytes().splitlines()]
            for row in rows:
                original_path = source/("TinyStories-train.txt" if "-train-" in row["id"] else "TinyStories-valid.txt")
                original = original_path.read_bytes()[row["source_start_byte"]:row["source_stop_byte"]]
                self.assertEqual((imported/row["path"]).read_bytes(), original)
                self.assertEqual(sha(original), row["raw_sha256"])
                if row["split"] != "test":
                    text = unicodedata.normalize("NFC", original.decode().replace("\r\n", "\n").replace("\r", "\n")).strip("\n")
                    independent = int.from_bytes(hashlib.sha256(("small-lm-study-v1:"+sha(text.encode())).encode()).digest(), "big") % 10
                    self.assertEqual(row["train_development_bucket"], independent)
                    self.assertEqual(row["split"], "train" if independent < 8 else "validation")
            # NFC-equivalent stories share the bucket and observed exact group.
            self.assertEqual(rows[32]["source_group"], rows[33]["source_group"])
            prepared = root/"prepared"
            result = prepare(imported/"records.jsonl", prepared)
            self.assertEqual(len(result["audit"]["cross_split_quarantined_ids"]), 2)
            self.assertTrue(verify(imported/"records.jsonl", prepared)["passed"])
            with self.assertRaisesRegex(ValueError, "already exists"):
                convert(lock_path, source, imported)

    def test_locked_source_change_fails_before_conversion_output(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            path, source, *_ = fixture(root)
            with (source/"TinyStories-train.txt").open("ab") as f:
                f.write(b"x")
            with self.assertRaisesRegex(ValueError, "full source identity"):
                convert(path, source, root/"no-output")
            self.assertFalse((root/"no-output").exists())

    def test_story_boundaries_partial_final_and_unicode(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/"source.txt"
            path.write_bytes("中🙂\r\n<|endoftext|>\r\nliteral <|endoftext|> inside\n<|endoftext|>\nunfinished".encode())
            stories = complete_prefix(path, 2)
            self.assertEqual(stories[0]["text"], "中🙂")
            self.assertEqual(stories[1]["text"], "literal <|endoftext|> inside")
            with self.assertRaisesRegex(ValueError, "not enough complete"):
                complete_prefix(path, 3)
            for raw in [b"<|endoftext|>\n", b"\xff\n<|endoftext|>\n"]:
                path.write_bytes(raw)
                with self.assertRaises((ValueError, UnicodeDecodeError)):
                    complete_prefix(path, 1)

    def test_lock_buckets_and_sizes_reject_ambiguous_values(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            path, _, _, _, lock = fixture(root)
            self.assertEqual(read_lock(path)[0]["repository"], lock["repository"])
            mutations = [
                lambda x: x["planned_subset"]["train_hash_buckets"].append(0),
                lambda x: x["planned_subset"].update(train_file_complete_stories=True),
                lambda x: x["files"][0].update(bytes=True),
            ]
            for mutation in mutations:
                bad = copy.deepcopy(lock)
                mutation(bad)
                path.write_text(json.dumps(bad), encoding="utf-8")
                with self.assertRaises(ValueError):
                    read_lock(path)

    def test_download_full_200_and_206_and_no_overwrite(self):
        body = "Original download fixture with UTF-8 字节.\n".encode()
        response = {
            "/whole": (200, {"Content-Length": len(body)}, body),
            "/range": (206, {"Content-Length": len(body), "Content-Range": f"bytes 0-{len(body)-1}/{len(body)}"}, body),
        }
        with server(response) as base, tempfile.TemporaryDirectory() as td:
            for name in ["whole", "range"]:
                path = Path(td)/name
                entry = {"url": base+"/"+name, "bytes": len(body), "sha256_from_lfs_metadata": sha(body)}
                receipt = download_file(entry, path)
                self.assertEqual(digest_file(path), (len(body), sha(body)))
                self.assertTrue(receipt["full_file_verified"])
                self.assertFalse(path.with_name(name+".partial").exists())
                with self.assertRaisesRegex(ValueError, "already exists"):
                    download_file(entry, path)

    def test_download_rejects_prefix_wrong_length_encoding_and_digest(self):
        body = b"complete fixture"
        responses = {
            "/prefix": (206, {"Content-Range": f"bytes 0-2/{len(body)}", "Content-Length": 3}, body[:3]),
            "/length": (200, {"Content-Length": 3}, body[:3]),
            "/encoding": (200, {"Content-Encoding": "gzip"}, body),
            "/digest": (200, {"Content-Length": len(body)}, body),
            "/short": (200, {}, body[:3]),
            "/long": (200, {}, body+b"x"),
        }
        with server(responses) as base, tempfile.TemporaryDirectory() as td:
            for name in responses:
                path = Path(td)/name[1:]
                entry = {"url": base+name, "bytes": len(body),
                         "sha256_from_lfs_metadata": "0"*64 if name == "/digest" else sha(body)}
                with self.assertRaises(ValueError):
                    download_file(entry, path)
                self.assertFalse(path.exists())
                if name in ["/digest", "/short", "/long"]:
                    self.assertTrue(path.with_name(path.name+".partial").exists())

    def test_acquisition_receipt_and_preserved_failure(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            path, source, _, _, lock = fixture(root)
            responses = {"/"+entry["filename"]: (200, {"Content-Length": entry["bytes"]}, (source/entry["filename"]).read_bytes())
                         for entry in lock["files"]}
            with server(responses) as base:
                for entry in lock["files"]:
                    entry["url"] = base+"/"+entry["filename"]
                path.write_text(json.dumps(lock), encoding="utf-8")
                receipt = acquire(path, root/"good")
                self.assertEqual(len(receipt["files"]), 2)
                lock["files"][1]["sha256_from_lfs_metadata"] = "0"*64
                path.write_text(json.dumps(lock), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "SHA mismatch"):
                    acquire(path, root/"failed")
            self.assertTrue((root/"failed/TinyStories-train.txt").exists())
            self.assertTrue((root/"failed/TinyStories-valid.txt.partial").exists())
            failure = json.loads((root/"failed/failure.json").read_bytes())
            self.assertEqual(len(failure["completed_files"]), 1)
            self.assertTrue(failure["partial_files_preserved"])


if __name__ == "__main__":
    unittest.main()
