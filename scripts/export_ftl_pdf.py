"""Export a faithful raster PDF backup from the eight authored slide renders.

The PPTX remains the editable master. This fallback avoids the bundled native
PDF export's missing standard-font module and does not claim selectable text.
"""
import argparse
from pathlib import Path

from reportlab.pdfgen import canvas


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=root / "docs" / "apresentacao" / "aquaclima-ftl.pdf")
    parser.add_argument("--renders", type=Path, default=root / "build" / "ftl-presentation")
    parser.add_argument("--pages", type=int, default=8)
    parser.add_argument("--title", default="AquaClima - Future Tech Leaders")
    args = parser.parse_args()
    images = [args.renders / f"slide-{i:02}.png" for i in range(1, args.pages + 1)]
    if not images or not all(path.is_file() for path in images):
        raise FileNotFoundError("Render every requested slide before creating the PDF backup")
    output = args.output
    pdf = canvas.Canvas(str(output), pagesize=(960, 540), pageCompression=1)
    pdf.setTitle(args.title)
    pdf.setAuthor("Randerson Sousa de Sá Nunes")
    pdf.setSubject("Raster presentation backup; editable master supplied as PPTX")
    for image_path in images:
        pdf.drawImage(str(image_path), 0, 0, width=960, height=540)
        pdf.showPage()
    pdf.save()
    print(output)


if __name__ == "__main__":
    main()
