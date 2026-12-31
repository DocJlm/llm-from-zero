"""Exercise pre-publication checks with temporary files and in-memory metadata only."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import check_draft as draft
import site_release as site


def sha(body):
    return sha256(body).hexdigest()


class DraftMetadata(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.transport = self.root/"transport.json"
        self.commit = "d"*40
        self.tag = "v1.2.3"
        self.archive = self.root/site.archive_name(self.commit)
        self.archive.write_bytes(b"sample")
        self.expected = sha(b"sample")
        self.spec = dict(release={"report.zip":dict(bytes=4, sha256=sha(b"data"))})
        self.receipt = dict(tag=self.tag, commit=self.commit, package=self.archive.name, records=dict(version="reader"),
                            rehearsal=False, uploaded=False, gzip_bytes=6, gzip_sha256=self.expected,
                            consumer=site.digest(Path(site.__file__)), tree_deployed=dict(files=2),
                            trees=dict(release=draft.tree({"report.zip":(4,sha(b"data"))})))
        self.store_receipt()
        self.a = dict(name="report.zip", id=16, digest="sha256:"+sha(b"data"), size=4, state="uploaded")
        self.b = dict(name=self.archive.name, id=19, digest="sha256:"+self.expected, size=6, state="uploaded")
        self.info = dict(id=20, tag_name=self.tag, draft=True, prerelease=False, assets=[self.a,self.b])
        self.responses = {"releases/20":self.info, "releases/20/assets?per_page=100&page=1":[self.b,self.a]}
        for module, attr, value in [(site,"contract",self.spec), (draft.subprocess,"check_output",self.commit)]:
            obj = patch.object(module,attr,return_value=value)
            obj.start()
            self.addCleanup(obj.stop)
        remote = patch.object(draft,"fetch",side_effect=self.responses.__getitem__)
        self.remote = remote.start()
        self.addCleanup(remote.stop)

    def store_receipt(self):
        (self.root/"receipt.json").write_text(json.dumps(self.receipt),"utf8")
        transport = dict(prepared=self.receipt, read_back=self.receipt["tree_deployed"], uploaded=False)
        self.transport.write_text(json.dumps(transport),"utf8")

    def verify(self):
        return draft.check_draft(self.root,self.transport,20,self.expected)

    def test_checks_metadata_without_public_urls_or_publishing(self):
        self.assertEqual(self.verify(),dict(scope="draft metadata only",release_id=20,tag=self.tag,
                         reviewed_source=self.commit,uploads=2,bytes=10))
        self.assertEqual([r.args[0] for r in self.remote.call_args_list],list(self.responses))
        with self.assertRaises(ValueError):
            site.public_metadata(self.tag,self.commit,self.expected,self.spec,self.info,self.commit)

    def test_rehearsal_unmatched_local_inputs_and_source_fail_before_api(self):
        for key, bad in [("tag","first-edition-rehearsal"), ("rehearsal",True), ("commit","a"*40),
                         ("records",{"version":"author"}), ("trees",{"release":{}}), ("consumer","a"*64),
                         ("gzip_bytes",42), ("gzip_sha256","a"*64)]:
            with self.subTest(key=key), patch.dict(self.receipt,{key:bad}), self.assertRaises(ValueError):
                self.store_receipt()
                self.verify()
        self.store_receipt()
        self.transport.write_text(json.dumps(dict(prepared=self.receipt,uploaded=False,read_back={})), "utf8")
        with self.assertRaises(ValueError):
            self.verify()
        self.store_receipt()
        self.archive.write_bytes(b"edited")
        with self.assertRaises(ValueError):
            self.verify()
        self.remote.assert_not_called()

    def test_draft_rejects_misdirected_or_unreviewed_uploads(self):
        for key, bad in [("draft",False), ("prerelease",True), ("tag_name","v1.2.4"), ("id",44),
                         ("assets",[self.a]), ("assets",[self.a,self.b,dict(self.a,name="extra.txt")])]:
            with self.subTest(key=key), patch.dict(self.info,{key:bad}), self.assertRaises(ValueError):
                self.verify()
        endpoint = "releases/20/assets?per_page=100&page=1"
        for row in [dict(self.b,id=66),dict(self.b,digest=None),dict(self.b,state="new")]:
            with patch.dict(self.responses,{endpoint:[self.a,row]}), self.assertRaises(ValueError):
                self.verify()
        with patch.dict(self.b,size=10), self.assertRaisesRegex(ValueError,"Draft site size"):
            self.verify()


class CLITransport(unittest.TestCase):
    def test_cli_only_gets_metadata_from_the_expected_repository(self):
        with patch.object(subprocess,"run",return_value=subprocess.CompletedProcess([],0,b"{}")) as proc:
            self.assertEqual(draft.fetch("releases/20"),{})
            self.assertEqual(proc.call_args.args[0],["gh","api","--hostname","github.com","--method","GET",
                                                    "repos/DocJlm/llm-from-zero/releases/20"])
