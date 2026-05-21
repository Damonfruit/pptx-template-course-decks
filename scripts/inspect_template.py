from __future__ import annotations

import argparse
from pathlib import Path
from zipfile import ZipFile

from lxml import etree


NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect a PPTX template package.")
    parser.add_argument("template", help="Path to template .pptx")
    args = parser.parse_args()

    template = Path(args.template).resolve()
    with ZipFile(template, "r") as z:
        pres = etree.fromstring(z.read("ppt/presentation.xml"))
        slides = pres.xpath("count(.//p:sldIdLst/p:sldId)", namespaces=NS)
        masters = [n for n in z.namelist() if n.startswith("ppt/slideMasters/slide")]
        layouts = [n for n in z.namelist() if n.startswith("ppt/slideLayouts/slide")]
        notes = [n for n in z.namelist() if n.startswith("ppt/notesSlides/notesSlide")]
        print(f"template: {template}")
        print(f"slides: {int(slides)}")
        print(f"masters: {len(masters)}")
        print(f"layouts: {len(layouts)}")
        print(f"notes: {len(notes)}")


if __name__ == "__main__":
    main()
