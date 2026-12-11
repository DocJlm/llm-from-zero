"""Repeat study-routes after the theme-only fix. Preserve the initial evidence."""
from importlib import import_module
import sys

from part17_reader_zip import HERE, read

NAME = "heading-return"
PORT = 4273
original = import_module("study-routes")
links = original.links
stage = original.stage
stage.STEM = original.NAME = original.previous.NAME = NAME
stage.RECEIPT = HERE / (NAME + "-stage.json")


def sources(folder, mode):
    links.inspect(folder, "staged")
    return original.previous.sources(folder, mode)


def ordinary():
    receipt = read(HERE / (NAME + "-build.json"))
    assert links.git("diff", "--name-only", links.EDIT, receipt["commit"], "--", "docs") == (
        "docs/.vitepress/theme/components/ReadingProgress.vue")
    links.inspect(original.previous.NORMAL, "staged")
    original.previous.ordinary()
    assert read(HERE / (NAME + "-routes.json")) == read(HERE / "study-routes-routes.json")


def browser(cli, port, mode):
    import_module("heading-return-delay").verify(cli, port, mode)
    original.browser(cli, port, mode)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable checks")
    if sys.argv[1:] == ["ordinary"]:
        ordinary()
    elif sys.argv[1:] == ["stage"]:
        stage.build()
    elif sys.argv[1] == "browser" and len(sys.argv) == 3:
        browser(sys.argv[2], PORT, "ordinary")
    else:
        raise ValueError(sys.argv[1:])
