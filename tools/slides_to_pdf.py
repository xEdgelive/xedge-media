#!/usr/bin/env python3
"""Put a carousel's slides into one PDF, for LinkedIn's document posts.

Usage:
    python3 tools/slides_to_pdf.py cards/2026-11-30 --name guess-the-cut --title "One margin, three cuts"

It reads cards/<date>/<name>-01.jpg, <name>-02.jpg and so on (the files render_carousel.py
writes) and writes cards/<date>/<name>.pdf: one page per slide, in order, each page the size of
its slide. LinkedIn shows a PDF posted as a document as a carousel people swipe through in
the feed; separate images only show as a grid. Buffer posts the PDF by its raw GitHub link
as a LinkedIn document asset, with a title and slide 1 as its thumbnail.

The slides go into the PDF exactly as rendered: each JPEG is embedded as it is, never
re-compressed, so the PDF holds nothing the slides don't already show. It refuses:
- fewer than 2 or more than 20 slides, or a gap in the numbering (01, 02, 04);
- slides that aren't all the same size, or a JPEG that isn't greyscale or RGB;
- a PDF that already exists (Buffer fetches the file when the post publishes, so a file a
  post uses must never change);
- a title that is empty or longer than 100 characters.

Standard library only. It prints the PDF's path, page count, size and title as JSON.
"""
import argparse
import json
import pathlib
import re
import sys

MIN_SLIDES, MAX_SLIDES, MAX_TITLE = 2, 20, 100
SOF_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def jpeg_info(data: bytes, name: str) -> tuple:
    """Width, height and colour components from a JPEG's frame header."""
    if data[:2] != b"\xff\xd8":
        sys.exit(f"{name} isn't a JPEG.")
    i = 2
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            sys.exit(f"{name}: can't read its JPEG markers.")
        marker = data[i + 1]
        if marker == 0xFF:          # padding before a marker
            i += 1
            continue
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        length = int.from_bytes(data[i + 2:i + 4], "big")
        if marker in SOF_MARKERS:
            height = int.from_bytes(data[i + 5:i + 7], "big")
            width = int.from_bytes(data[i + 7:i + 9], "big")
            components = data[i + 9]
            return width, height, components
        if marker == 0xDA:          # start of scan with no frame header before it
            break
        i += 2 + length
    sys.exit(f"{name}: no frame header found.")


def pdf_text(value: str) -> bytes:
    """A PDF text string in UTF-16BE hex, so any character is safe."""
    return b"<FEFF" + value.encode("utf-16-be").hex().upper().encode("ascii") + b">"


def build_pdf(slides: list, title: str) -> bytes:
    objects = {}                       # number -> body bytes
    page_numbers = []
    next_number = 3                    # 1 is the catalog, 2 the page tree
    for data, width, height, components in slides:
        image, content, page = next_number, next_number + 1, next_number + 2
        next_number += 3
        colour = b"/DeviceRGB" if components == 3 else b"/DeviceGray"
        objects[image] = (b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace "
                          % (width, height) + colour +
                          b" /BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\nstream\n" % len(data)
                          + data + b"\nendstream")
        draw = b"q %d 0 0 %d 0 0 cm /Slide Do Q" % (width, height)
        objects[content] = b"<< /Length %d >>\nstream\n" % len(draw) + draw + b"\nendstream"
        objects[page] = (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] " % (width, height) +
                         b"/Resources << /XObject << /Slide %d 0 R >> >> /Contents %d 0 R >>" % (image, content))
        page_numbers.append(page)
    info = next_number
    objects[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[2] = (b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % n for n in page_numbers) +
                  b"] /Count %d >>" % len(page_numbers))
    objects[info] = b"<< /Title " + pdf_text(title) + b" /Producer " + pdf_text("xEdge slides_to_pdf.py") + b" >>"

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = {}
    for number in sorted(objects):
        offsets[number] = len(out)
        out += b"%d 0 obj\n" % number + objects[number] + b"\nendobj\n"
    xref = len(out)
    count = max(objects) + 1
    out += b"xref\n0 %d\n0000000000 65535 f \n" % count
    for number in range(1, count):
        out += b"%010d 00000 n \n" % offsets[number]
    out += b"trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (count, info, xref)
    return bytes(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("folder", help="the slides' folder, such as cards/2026-11-30")
    parser.add_argument("--name", required=True, help="the carousel's name, as given to render_carousel.py")
    parser.add_argument("--title", required=True, help="the document title LinkedIn shows")
    args = parser.parse_args()

    folder = pathlib.Path(args.folder)
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", args.name):
        sys.exit("--name must be lowercase words joined by hyphens, as render_carousel.py names slides.")
    title = " ".join(args.title.split())
    if not title or len(title) > MAX_TITLE:
        sys.exit(f"--title must be 1 to {MAX_TITLE} characters.")
    target = folder / f"{args.name}.pdf"
    if target.exists():
        sys.exit(f"{target} already exists; a file a post uses must never change.")

    found = sorted(folder.glob(f"{args.name}-[0-9][0-9].jpg"))
    numbers = [int(p.stem.rsplit("-", 1)[1]) for p in found]
    if numbers != list(range(1, len(numbers) + 1)):
        sys.exit(f"Slides must be numbered from 01 with no gaps; found {numbers or 'none'} in {folder}.")
    if not MIN_SLIDES <= len(found) <= MAX_SLIDES:
        sys.exit(f"A document needs {MIN_SLIDES} to {MAX_SLIDES} slides; found {len(found)}.")

    slides, sizes = [], set()
    for path in found:
        data = path.read_bytes()
        width, height, components = jpeg_info(data, path.name)
        if components not in (1, 3):
            sys.exit(f"{path.name} has {components} colour components; only greyscale or RGB JPEGs go in.")
        sizes.add((width, height))
        slides.append((data, width, height, components))
    if len(sizes) != 1:
        sys.exit(f"The slides aren't all the same size: {sorted(sizes)}.")

    pdf = build_pdf(slides, title)
    target.write_bytes(pdf)
    width, height = sizes.pop()
    print(json.dumps({"pdf": str(target), "pages": len(slides), "page_size": f"{width}x{height}",
                      "bytes": len(pdf), "title": title}, ensure_ascii=False))


if __name__ == "__main__":
    main()
