"""Verify local links and SVG cards in the published profile Markdown."""

from pathlib import Path
import subprocess
import sys
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]
DOCUMENTS = ("README.md", "profile-text.md", "stats/public-engineering.md")
SVG = "{http://www.w3.org/2000/svg}svg"


def check_document(document):
    path = ROOT / document
    if not path.resolve().is_relative_to(ROOT) or not path.is_file():
        raise ValueError(f"Missing profile document: {document}")
    markdown = subprocess.check_output(
        ["cmark-gfm", "--to", "xml", "--extension", "table", str(path)]
    )
    errors = []
    for element in ET.fromstring(markdown).iter():
        destination = element.get("destination")
        if not destination:
            continue
        url = urlsplit(destination)
        if url.scheme or url.netloc or not url.path:
            continue
        link_path = unquote(url.path)
        base = ROOT if link_path.startswith("/") else path.parent
        target = (base / link_path.lstrip("/")).resolve()
        is_image = element.tag == "{http://commonmark.org/xml/1.0}image"
        if (
            not target.is_relative_to(ROOT)
            or not target.exists()
            or (is_image and not target.is_file())
        ):
            errors.append(f"{document}: missing local target {destination}")
        elif target.suffix.lower() == ".svg":
            try:
                if ET.parse(target).getroot().tag != SVG:
                    raise ValueError("expected an SVG document")
            except (OSError, ValueError, ET.ParseError) as error:
                errors.append(f"{document}: {destination}: {error}")
    return errors


if __name__ == "__main__":
    errors = [error for document in DOCUMENTS for error in check_document(document)]
    if errors:
        sys.exit("\n".join(errors))
    print(f"Verified local link targets and SVG cards in {len(DOCUMENTS)} profile documents.")
