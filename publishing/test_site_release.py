"""Local tests only. A tiny book and controlled responses exercise rejection paths."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import site_release as site


def h(raw):
    return sha256(raw).hexdigest()


class Distribution(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.head, self.tag = "e"*40, "v1.0.0"
        self.big, self.small = "remote.zip", "labs/a/small.zip"
        self.page = "zh-cn/index.html"
        self.url = site.ASSETS+self.tag+"/"+self.big
        self.src = {k:b"x" for k in ("index.html","404.html","hashmap.json","sitemap.xml")}
        self.src.update({self.small:b"small", site.CHART:b"chart",
            self.page:f'<a href="{self.url}">B</a><a href="/llm-from-zero/{self.small}">A</a>'.encode()})
        self.spec = dict(catalog={self.page},chart=h(b"chart"),
                         labs={self.small:h(b"small"),"labs/b/remote.zip":h(b"big")},
                         release={self.big:dict(path="labs/b/remote.zip",bytes=3,sha256=h(b"big"))})
        self.name = site.archive_name(self.head)
        self.archive = self.pack()
        self.digest = site.digest(self.archive)
        self.bodies = {self.big:b"big", self.name:self.archive.read_bytes()}
        self.info = dict(tag_name=self.tag, draft=False, prerelease=False, published_at="2026-01-01T00:00:00Z",
                         assets=[dict(name=k,size=len(body),digest="sha256:"+h(body),state="uploaded",
                                      browser_download_url=site.ASSETS+self.tag+"/"+k)
                                 for k,body in self.bodies.items()])

    def pack(self, extra=None):
        name = self.root/"test.tar.gz"
        with tarfile.open(name,"w:gz") as tf:
            for path, b in self.src.items():
                f = tarfile.TarInfo(path)
                f.size = len(b)
                tf.addfile(f,BytesIO(b))
            if extra:
                tf.addfile(extra)
        return name

    def verify(self):
        return site.public_metadata(self.tag,self.head,self.digest,self.spec,self.info,self.head)

    def download(self, url, size, output=None):
        body = self.bodies[url.rsplit("/",1)[1]]
        return site.checksum(BytesIO(body),size,output)

    def deliver(self):
        return site.materialize(self.verify(),self.tag,self.head,self.digest,
                                self.root/"published",self.spec,self.download)

    def bad_site(self, extra=None):
        archive = self.pack(extra)
        with TemporaryDirectory(dir=self.root) as target, self.assertRaises(ValueError):
            site.restore(archive,site.digest(archive),Path(target)/"output",self.tag,self.spec)

    def test_small_rehearsal(self):
        report, rows = self.deliver()
        self.assertEqual((report["pages"],report["remote"],report["local"]),(1,1,1))
        self.assertEqual(rows,{k:(len(v),h(v)) for k,v in self.src.items()})
        for key,b in self.src.items():
            self.assertEqual((self.root/"published"/key).read_bytes(),b)
        with self.assertRaises(FileExistsError):
            self.deliver()

    def test_tag_identity(self):
        for tag in ["first-edition-rehearsal","main","v1.0.0-rc1","v1/2/3","v1.0.0."]:
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                site.public_tag(tag)
        with self.assertRaises(ValueError):
            site.public_metadata(self.tag,self.head,self.digest,self.spec,self.info,"a"*40)

    def test_publication_status(self):
        for key, value in [("draft",True),("prerelease",True),("tag_name","v1.0.1"),("published_at",None)]:
            with patch.dict(self.info,{key:value}), self.assertRaises(ValueError):
                self.verify()

    def test_malformed_inventory(self):
        a,b = self.info["assets"]
        for rows in [[a],[b],[a,b,b],[b,dict(a,digest=None)],[b,dict(a,state="new")],
                     [b,dict(a,size=2)],[b,dict(a,browser_download_url="https://example.invalid/remote.zip")]]:
            with patch.dict(self.info,assets=rows), self.assertRaises(ValueError):
                self.verify()

    def test_unapproved_archive_digest(self):
        self.digest = "0"*64
        with self.assertRaises(ValueError):
            self.verify()
        with self.assertRaises(ValueError):
            site.restore(self.archive,self.digest,self.root/"out",self.tag,self.spec)
        self.assertFalse((self.root/"out").exists())

    def test_transferred_bytes(self):
        for name, body in self.bodies.items():
            for altered in (body[:-1],body+b"x",b"x"+body[1:]):
                with patch.dict(self.bodies,{name:altered}), self.assertRaises(ValueError):
                    self.deliver()
                self.assertFalse((self.root/"published").exists())

    def test_changed_paths(self):
        for path in ["../escape","/absolute","d:/lab","a\\b",".git/config","labs/.hidden",
                     "index.html","INDEX.HTML","a//b"]:
            with self.subTest(path=path):
                self.bad_site(tarfile.TarInfo(path))
        self.assertFalse((self.root/"escape").exists())

    def test_links_and_special_files(self):
        for kind in (tarfile.SYMTYPE,tarfile.LNKTYPE,tarfile.DIRTYPE,tarfile.FIFOTYPE):
            member = tarfile.TarInfo("nonfile")
            member.type = kind
            self.bad_site(member)

    def test_missing_page_and_wrong_included_bytes(self):
        for filename in list(self.src):
            with patch.dict(self.src):
                del self.src[filename]
                self.bad_site()
        for k in [self.small,site.CHART,"labs/b/remote.zip","labs/history.zip"]:
            with patch.dict(self.src,{k:b"different"}):
                self.bad_site()

    def test_stale_urls(self):
        for previous, changed in [(self.tag,"first-edition-rehearsal"),(self.small,"not-there.zip"),
                                  (site.PREFIX,"/else/")]:
            with patch.dict(self.src,{self.page:self.src[self.page].replace(previous.encode(),changed.encode())}):
                self.bad_site()

    def test_no_network_on_private_branch_or_automatic_event(self):
        env = dict(GITHUB_REPOSITORY=site.REPO,GITHUB_EVENT_NAME="workflow_dispatch",
                   GITHUB_REF_NAME=self.tag,GITHUB_SHA=self.head,GITHUB_REF="refs/tags/"+self.tag,
                   PUBLIC_REPO="public",APPROVED_SHA256=self.digest)
        for key, bad in [("GITHUB_REPOSITORY","someone/book"),("GITHUB_EVENT_NAME","push"),
                         ("GITHUB_REF","refs/heads/main"),("PUBLIC_REPO","private")]:
            with patch.dict(site.os.environ,{**env,key:bad}),patch("sys.argv",["site_release.py","out"]), \
                    patch.object(site,"get_json") as network, self.assertRaises(ValueError):
                site.main()
            network.assert_not_called()


if __name__ == "__main__":
    unittest.main()
