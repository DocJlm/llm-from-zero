"""Build or verify the local release layout for the fourth-part project."""
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import HERE, read, write

stage=import_module("joint-evidence-stage")
stage.STEM="topic-project"
stage.RECEIPT=HERE/"topic-project-stage.json"
review=import_module("pages-rehearsal-verify")


if __name__=="__main__":
    if len(sys.argv)==1:
        stage.build()
    else:
        folder=Path(sys.argv[1]).resolve(strict=True)
        staged=stage.verify(folder)
        normal=read(HERE/"topic-project-render.json")
        files=review.deploy.compare_downloads(folder,read(HERE/"topic-project-build.json"),staged)
        verify=review.verify_site(folder/"pages")
        assert verify["checks"]==normal["site"]["checks"] and verify["sitemap_urls"]==normal["site"]["sitemap_urls"]
        assert files["checked_zip_targets"]==normal["archives"] and files["catalog_html"]==normal["math"]["pages"]
        assert files["site_bytes"]==staged["site_bytes"] and files["assets"]==staged["assets"]
        write(HERE/"topic-project-stage-files.json",dict(stage=staged["commit"],regular=normal["commit"],files=files,site=verify))
        print(files["site_zip_targets"],files["assets"],files["site_bytes"],files["html"])
