"""Small stage fixtures. No network access, tag creation, installation or deployment."""
from hashlib import sha1, sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import check_local
import prepare
import site_release as site


def emit(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(value if isinstance(value, bytes) else json.dumps(value).encode())


class LocalStage(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stage = self.root/"stage"
        self.package = self.root/"transport"
        self.pages = self.stage/"pages"
        self.tag = "first-edition-rehearsal"
        self.head = "a"*40
        self.public = self.root/"docs/public"
        self.script = self.pages/"assets/example.js"
        self.reader = self.pages/"zh-cn/start.html"
        self.remote = self.stage/"release/lesson.zip"
        self.manifest = self.stage/"manifest.json"
        self.receipt = self.package/"receipt.json"
        self.changed = False
        self.sources = {
            "labs/a/tiny.zip": b"tiny",
            "labs/a/.gitignore": b"ignored\n",
            "labs/b/lesson.zip": b"lesson",
            "labs/c/archive.zip": b"past",
            "figures/one.svg": b"<svg/>",
        }
        def entry(k):
            raw = self.sources[k]
            return dict(path=k,bytes=len(raw),sha256=sha256(raw).hexdigest())
        self.live = entry("labs/b/lesson.zip")
        self.history = entry("labs/c/archive.zip")
        hashes = "".join(entry(k)["sha256"]+"  "+k+"\n" for k in ["labs/a/tiny.zip",self.live["path"]])
        self.sources[site.CHART] = hashes.encode()
        for key,data in self.sources.items():
            emit(self.public/key,data)
        emit(self.root/"scripts/pages-downloads.json",dict(release=[self.live],history=[self.history]))
        emit(self.root/"docs/.vitepress/theme/data/catalog.json",[dict(slug="start")])
        emit(self.root/"publishing/site_release.py",Path(site.__file__).read_bytes())
        spec = site.contract(self.root)
        self.spec = spec
        for mod,attr,value in [
                (prepare,"ROOT",self.root), (prepare,"git",self.git),
                (prepare,"contract",lambda:spec), (site,"contract",lambda:spec),
                (prepare,"inspect_records",self.records),
                (prepare.subprocess,"check_output",self.tree_output)]:
            scoped = patch.object(mod,attr,value)
            scoped.start()
            self.addCleanup(scoped.stop)
        self.make_fixture(self.tag)

    def records(self, commit, stage, release, rehearsal):
        self.assertEqual((commit,stage,release),(self.head,self.stage,self.spec["release"]))
        self.assertEqual(rehearsal,json.loads(self.manifest.read_bytes())["tag"] == self.tag)
        return dict(version="reader",fixture=True)

    def tree_output(self,cmd,cwd):
        self.assertEqual(cmd,["git","ls-tree","-rz",self.head+":docs/public"])
        self.assertEqual(cwd,self.root)
        def row(key,raw):
            blob = sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
            return f"100644 blob {blob}\t{key}\0".encode()
        return b"".join(row(k,v) for k,v in sorted(self.sources.items()))

    def git(self,cmd,*args):
        if cmd=="rev-parse":
            return "\n".join(self.head for _ in args)
        if cmd=="diff":
            self.assertIn(".github/workflows/pages.yml",args)
            self.assertIn("publishing/site_release.py",args)
            return "publishing/site_release.py" if self.changed else ""
        self.assertEqual(cmd,"ls-files")
        return ""

    def make_fixture(self,tag):
        url = site.ASSETS+tag+"/lesson.zip"
        html = f'<a href="{url}">large</a><a href="{site.PREFIX}labs/a/tiny.zip">tiny</a>'
        data = {k:v for k,v in self.sources.items() if k not in (self.history["path"],self.live["path"])}
        data.update({"zh-cn/start.html":html.encode(),"assets/example.js":b"one",
                     "index.html":b"home","404.html":b"404","hashmap.json":b"{}","sitemap.xml":b"map"})
        for key,value in data.items():
            emit(self.pages/key,value)
        emit(self.remote,b"lesson")
        emit(self.manifest,dict(tag=tag,uploaded=False,files=len(data),bytes=sum(map(len,data.values())),
                                releaseBytes=6,release=[dict(self.live,name="lesson.zip",url=url)],
                                historicalOnly=[self.history]))

    def pack(self):
        return prepare.make(self.stage,self.head,self.package)

    def inspect(self,reference=None):
        with patch.object(check_local,"transfer",return_value="verified") as transport:
            result = check_local.inspect(self.stage,self.package,self.root,None,reference)
            transport.assert_called_once()
            self.assertEqual(result,"verified")
            return transport.call_args.args

    def test_fresh_stage_matches_receipt_and_replays(self):
        proof = self.pack()
        self.assertEqual(proof["public"],dict(tracked=6,included=4,release=1,historical=1))
        self.assertEqual(proof["trees"]["pages"]["files"],proof["tree_deployed"]["files"]+1)
        received,local,_,_ = self.inspect(self.receipt)
        self.assertEqual(received,proof)
        self.assertEqual(local["lesson.zip"],self.remote)
        self.assertEqual(local[proof["package"]],self.package/proof["package"])
        with self.assertRaises(FileExistsError):
            self.pack()

    def test_versioned_local_tag_and_wrong_flags(self):
        self.make_fixture("v1.0.0")
        proof = self.pack()
        self.assertFalse(proof["rehearsal"])
        self.inspect()
        for tag,flag in [(self.tag,False),("v1.0.0",True),("latest",False)]:
            with self.subTest(tag=tag),self.assertRaises(ValueError):
                check_local.local_tag(dict(proof,tag=tag,rehearsal=flag))
        with self.assertRaises(ValueError):
            check_local.local_tag(dict(proof,uploaded=True))

    def test_same_size_page_or_script_change_is_not_the_package(self):
        self.pack()
        for path in [self.reader,self.script]:
            original = path.read_bytes()
            path.write_bytes(original[:-1]+b"!")
            with self.subTest(path=path.name),self.assertRaisesRegex(ValueError,"Stage changed"):
                self.inspect()
            path.write_bytes(original)

    def test_untracked_public_file_and_mismatched_source(self):
        extra = self.public/"notes.local"
        emit(extra,b"untracked fixture")
        with self.assertRaisesRegex(ValueError,"Public directory"):
            self.pack()
        extra.unlink()
        self.changed = True
        with self.assertRaisesRegex(ValueError,"Source changed"):
            self.pack()
        self.assertFalse(self.package.exists())

    def test_missing_or_changed_picture_and_ignored_member(self):
        for path in [self.pages/"figures/one.svg",self.pages/"labs/a/.gitignore"]:
            original = path.read_bytes()
            emit(path,b"?"*len(original))
            with self.assertRaisesRegex(ValueError,"public bytes"):
                self.pack()
            path.unlink()
            with self.assertRaisesRegex(ValueError,"Missing public file"):
                self.pack()
            emit(path,original)

    def test_wrong_source_archive_and_transfer_size(self):
        proof = self.pack()
        emit(self.remote,b"Lesson")
        with self.assertRaisesRegex(ValueError,"Wrong staged assets"):
            self.inspect()
        emit(self.remote,b"lesson")
        archive = self.package/proof["package"]
        data = archive.read_bytes()
        for changed in (data[:-1],data[:-1]+bytes([data[-1]^1])):
            emit(archive,changed)
            with self.assertRaisesRegex(ValueError,"archive changed"):
                self.inspect()

    def test_stale_reference_and_altered_receipt(self):
        proof = self.pack()
        stale = self.root/"previous.json"
        emit(stale,dict(proof,gzip_sha256="f"*64))
        with self.assertRaisesRegex(ValueError,"selected reference"):
            self.inspect(stale)
        emit(self.receipt,dict(proof,package="other.tar.gz"))
        with self.assertRaisesRegex(ValueError,"Stage changed"):
            self.inspect()

    def test_reject_incomplete_manifest_and_previous_input(self):
        manifest = json.loads(self.manifest.read_bytes())
        emit(self.manifest,dict(manifest,files=manifest["files"]+1))
        with self.assertRaisesRegex(ValueError,"stage size"):
            self.pack()
        emit(self.manifest,manifest)
        prior = self.pack()
        emit(self.receipt,dict(prior,manifest_sha256="f"*64))
        with self.assertRaisesRegex(ValueError,"earlier review"):
            prepare.make(self.stage,self.head,self.root/"alternate",self.receipt)


if __name__=="__main__":
    unittest.main()
