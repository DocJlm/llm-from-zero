"""Bind the local production build and package its Pages rehearsal with the same source trees."""
from importlib import import_module
import sys
from part17_reader_zip import HERE

review=import_module("smol-views")
stage=review.stage
stage.STEM="site-notices"
stage.RECEIPT=HERE/(stage.STEM+"-stage.json")


if __name__=="__main__":
    if sys.argv[1:]==["bind"]:
        review.bind(stage.STEM,"notices")
    elif sys.argv[1:]==["stage"]:
        stage.build()
    else:
        raise SystemExit("Expected bind or stage")
