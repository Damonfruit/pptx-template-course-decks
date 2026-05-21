from __future__ import annotations

import argparse
import re
from pathlib import Path
from zipfile import ZipFile

from lxml import etree


NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify generated PPTX decks structurally.")
    parser.add_argument("template", help="Path to the source template PPTX")
    parser.add_argument("deck_dir", help="Directory containing generated PPTX files")
    parser.add_argument("--slide-count", type=int, default=15)
    args = parser.parse_args()

    template = Path(args.template).resolve()
    deck_dir = Path(args.deck_dir).resolve()
    template_hashes = {}
    with ZipFile(template, "r") as z:
        template_hashes["master"] = z.read("ppt/slideMasters/slideMaster1.xml")
        template_hashes["layout"] = z.read("ppt/slideLayouts/slideLayout1.xml")
        template_hashes["theme"] = z.read("ppt/theme/theme1.xml")

    problems = []
    for pptx in sorted(deck_dir.glob("PPT*.pptx")):
        with ZipFile(pptx, "r") as z:
            pres = etree.fromstring(z.read("ppt/presentation.xml"))
            slide_ids = int(pres.xpath("count(.//p:sldIdLst/p:sldId)", namespaces=NS))
            slide_files = len([n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)])
            same = (
                z.read("ppt/slideMasters/slideMaster1.xml") == template_hashes["master"]
                and z.read("ppt/slideLayouts/slideLayout1.xml") == template_hashes["layout"]
                and z.read("ppt/theme/theme1.xml") == template_hashes["theme"]
            )
            if slide_ids != args.slide_count or slide_files != args.slide_count or not same:
                problems.append((pptx.name, slide_ids, slide_files, same))

    if problems:
        raise SystemExit(f"Structural check failed: {problems}")
    print(f"OK: verified {len(list(deck_dir.glob('PPT*.pptx')))} decks")


if __name__ == "__main__":
    main()
