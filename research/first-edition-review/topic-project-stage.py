"""Build or verify the local release layout for a reviewed reader build."""
import argparse
from importlib import import_module
from pathlib import Path

from part17_reader_zip import HERE, read, write

stage=import_module("joint-evidence-stage")
review=import_module("pages-rehearsal-verify")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",nargs="?",type=Path)
    parser.add_argument("--review",choices=("topic-project","shifted-windows"),default="topic-project")
    args=parser.parse_args()
    stem=args.review
    stage.STEM=stem
    stage.RECEIPT=HERE/(stem+"-stage.json")
    if args.folder is None:
        stage.build()
    else:
        folder=args.folder.resolve(strict=True)
        staged=stage.verify(folder)
        normal=read(HERE/(stem+"-render.json"))
        files=review.deploy.compare_downloads(folder,read(HERE/(stem+"-build.json")),staged)
        verify=review.verify_site(folder/"pages")
        assert verify["checks"]==normal["site"]["checks"] and verify["sitemap_urls"]==normal["site"]["sitemap_urls"]
        assert files["checked_zip_targets"]==normal["archives"] and files["catalog_html"]==normal["math"]["pages"]
        assert files["site_bytes"]==staged["site_bytes"] and files["assets"]==staged["assets"]
        write(HERE/(stem+"-stage-files.json"),dict(stage=staged["commit"],regular=normal["commit"],files=files,site=verify))
        print(files["site_zip_targets"],files["assets"],files["site_bytes"],files["html"])
