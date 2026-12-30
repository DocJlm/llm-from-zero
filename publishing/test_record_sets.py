"""Real records from the selected checkout plus small packaging failure cases."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile
import json
import warnings

import record_sets as sets


class RecordSets(TestCase):
    def test_rehearsal_and_release(self):
        self.assertEqual(sets.edition("author","author",True),"author")
        for rehearsal in (True, False):
            self.assertEqual(sets.edition("reader","reader",rehearsal),"reader")
            for pair in [("reader","author"),("author","reader"),("old","old")]:
                with self.assertRaises(ValueError):
                    sets.edition(*pair,rehearsal)
        with self.assertRaises(ValueError):
            sets.edition("author","author",False)

    def test_wrong_path_binding(self):
        row = {"copies":{"labs/right.txt":{"archive":"docs/public/labs/test.zip",
                                           "member":"pack/labs/wrong.txt"}},"reader":"1"*64}
        with self.assertRaises(ValueError):
            sets.by_archive({"labs/right.txt":row})

    def test_unrelated_duplicate_and_changed_member(self):
        name = "data/labs/report.json"
        groups = {"labs/a.zip":{name:sha256(b"123").hexdigest()}}
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            target=root/"pages/labs/a.zip"
            target.parent.mkdir(parents=True)
            for records in [[("other",b"123")],[(name,b"123"),(name,b"123")],[(name,b"124")]]:
                with self.subTest(records=records):
                    with warnings.catch_warnings(), ZipFile(target,"w") as archive:
                        warnings.filterwarnings("ignore",message="Duplicate name: .*",category=UserWarning)
                        for k,v in records:
                            archive.writestr(k,v)
                    with self.assertRaises(ValueError):
                        sets.members(root,{},groups)

    def test_separate_asset_is_read_from_release(self):
        name = "data/labs/report.json"
        groups = {"labs/a.zip":{name:sha256(b"123").hexdigest()}}
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for key,body in [("pages/labs/a.zip",b"123"), ("release/separate.zip",b"124")]:
                target=root/key
                target.parent.mkdir(parents=True)
                with ZipFile(target,"w") as archive:
                    archive.writestr(name,body)
            self.assertEqual(sets.members(root,{},groups)[0]["location"],"pages")
            with self.assertRaises(ValueError):
                sets.members(root,{"separate.zip":{"path":"labs/a.zip"}},groups)

    def test_complete_committed_records_and_staged_archives(self):
        commit=sets.profiles.git("rev-parse","HEAD").decode().strip()
        index=sets.profiles.table(sets.profiles.git("show",commit+":"+sets.profiles.TABLE))
        spec=json.loads(sets.profiles.git("show",commit+":scripts/pages-downloads.json"))
        moved={r["path"]:Path(r["path"]).name for r in spec["release"]}
        with TemporaryDirectory() as tmp:
            stage=Path(tmp)
            for name in sets.by_archive(index):
                target=stage/"release"/moved[name] if name in moved else stage/"pages"/name
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(sets.profiles.git("show",commit+":docs/public/"+name))
            receipt=sets.inspect_records(commit,stage,{moved[r["path"]]:r for r in spec["release"]},True)
        self.assertIn(receipt["version"],("author","reader"))
        self.assertEqual((receipt["experimentPaths"],receipt["profilePaths"]),(4205,346))
        self.assertEqual(sorted((r["location"],r["members"]) for r in receipt["archives"]),
                         [("pages",3),("pages",25),("release",6)])
