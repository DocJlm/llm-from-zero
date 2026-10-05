"""Check the footer related link specifically; the earlier return used the sidebar."""
import argparse
import importlib.util
from pathlib import Path
import json

spec = importlib.util.spec_from_file_location("driver", Path(__file__).with_name("browser-dense-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
parser = argparse.ArgumentParser()
parser.add_argument("--exe", required=True)
args = parser.parse_args()


def run(label, command, script=None):
    rec, value = driver.call(args.exe, "footer_" + label, command, script)
    assert rec["exit_code"] == 0
    return value


def follow(label, text):
    links = run(label + "_observed", ["eval", "--stdin"],
                "[...document.querySelectorAll('.VPDocFooter a')].map(a=>({text:a.textContent.trim(),href:a.href}))")
    selected = next(a for a in links if a["text"] == text)
    result = run(label + "_focus", ["eval", "--stdin"], """
(() => {
 const selected=%s;
 const a=[...document.querySelectorAll('.VPDocFooter a')].find(a=>a.textContent.trim()===selected.text&&a.href===selected.href);
 a.scrollIntoView({block:'center',behavior:'instant'}); a.focus();
 return {focused:document.activeElement===a,href:a.href,inFooter:!!a.closest('.VPDocFooter')};
})()
""" % json.dumps(selected, ensure_ascii=False))
    assert result["focused"] and result["inFooter"]
    run(label + "_enter", ["press", "Enter"])
    run(label + "_snapshot", ["snapshot", "-i"])
    assert run(label + "_url", ["get", "url"]).strip() == selected["href"]


follow("previous", "上一节先做一个不用神经网络的检索器")
follow("related", "怎样把问题和段落变成可比较的向量")
