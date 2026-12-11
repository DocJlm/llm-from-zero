"""Use the package actually saved by the mobile-width browser in the reader's three commands."""
import argparse
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import platform
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_STORED

from part17_reader_zip import ROOT, HERE, digest, write

LAB = "labs/answer-windows/answer-windows.zip"
SCRIPT = HERE/"zip-checksums-reader.js"


def measure(cli, work, ports):
    listing=(ROOT/"docs/public/labs/archive-checksums.txt").read_text("utf-8").splitlines()
    sample, = [line for line in listing if line.endswith("  "+LAB)]
    wanted=sample.split("  ")[0]
    tools={name:shutil.which(name) for name in ("pwsh","sha256sum","perl","shasum")}
    if not tools["shasum"] and tools["perl"]:
        # Git for Windows ships this extensionless Perl script beside its Perl modules.
        bundled=Path(tools["perl"]).parent/"core_perl"/"shasum"
        if bundled.is_file():
            tools["shasum"] = str(bundled)
    if not all(tools.values()):
        raise RuntimeError(f"Required local comparison tools: {tools}")
    with TemporaryDirectory(dir=work) as temp:
        folder=Path(temp)
        for port in ports:
            (folder / str(port)).mkdir()
        config=dict(ports=ports, saveTo=folder.as_posix(),rows=len(listing),sample=sample)
        script=folder/"read.js"
        script.write_text(SCRIPT.read_text("utf-8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
        ui=import_module("kimi-sparse").exercise(str(cli),script)
        commands=[
            [tools["pwsh"],"-NoProfile","-Command","(Get-FileHash -Algorithm SHA256 -LiteralPath ./answer-windows.zip).Hash"],
            [tools["sha256sum"],"./answer-windows.zip"],
            [tools["perl"],tools["shasum"],"-a","256","./answer-windows.zip"]]
        negative=folder/"changed"
        negative.mkdir()
        first=folder/str(ports[0])/"answer-windows.zip"
        raw = bytearray(first.read_bytes())
        raw[0] ^= 1
        (negative/first.name).write_bytes(raw)
        wrong=sha256(raw).hexdigest()
        assert wrong!=wanted
        cases=[]
        for case,expected in [(str(port), wanted) for port in ports]+[("changed",wrong)]:
            src=folder/case/first.name
            values=[]
            for command in commands:
                out=subprocess.check_output(command,cwd=src.parent)
                values.append(out.decode("utf8").strip().split()[0].lower())
            assert values==[expected]*3 and src.stat().st_size==len(raw)
            cases.append(dict(input=case,bytes=len(raw),computed=values,agrees_with_list=expected==wanted))
        renamed = folder/"my-copy.zip"
        shutil.copyfile(first, renamed)
        assert digest(renamed) == wanted
        repacked = folder/"repacked.zip"
        with ZipFile(first) as original, ZipFile(repacked, "w", compression=ZIP_STORED) as copy:
            names = original.namelist()
            assert len(names) == len(set(names))
            for name in names:
                member = ZipInfo(name, (2020, 1, 1, 0, 0, 0))
                member.create_system = 3
                member.external_attr = 0o100644 << 16
                copy.writestr(member, original.read(name), compress_type=ZIP_STORED)
        with ZipFile(first) as original, ZipFile(repacked) as copy:
            assert names == copy.namelist()
            assert all(original.read(name) == copy.read(name) for name in names)
        container = dict(renamed_sha256=digest(renamed), repacked_sha256=digest(repacked),
                         repacked_bytes=repacked.stat().st_size, identical_members=len(names))
        assert container["repacked_sha256"] != wanted
    return dict(container_comparison=container,platform=platform.platform(),tools=tools,download_sha256=wanted,cases=cases,
                reader_script_sha256=digest(SCRIPT),browser=ui)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("ports",type=int,nargs="+")
    args=parser.parse_args()
    result=measure(args.cli.resolve(strict=True),args.work.resolve(strict=True),args.ports)
    write(HERE/"zip-checksums-commands.json",result)
    print(result["browser"],[row["agrees_with_list"] for row in result["cases"]])
