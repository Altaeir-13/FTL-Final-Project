"""Build the editable report with the workspace Python and Pandoc."""

import argparse
import re
import subprocess
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.shared import Mm, Pt, RGBColor

SOURCE = Path("docs/ciclo05")
OUTPUT = Path("build/cycle05/materiais")


def template(path, *, revised):
    path.write_bytes(subprocess.check_output(["pandoc", "--print-default-data-file=reference.docx"]))
    document = Document(path)
    section = document.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.left_margin = section.right_margin = Mm(18)
    section.top_margin = Mm(17)
    section.bottom_margin = Mm(18)
    for name in ("Normal", "Body Text", "Title", "Subtitle", "Caption", *(f"Heading {i}" for i in range(1, 10))):
        style = document.styles[name]
        style.font.name = "Arial"
        style.font.color.rgb = RGBColor(0, 0, 0)
    normal = document.styles["Normal"]
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.12 if revised else 1.17
    normal.paragraph_format.space_after = Pt(4.5 if revised else 6)
    document.styles["Body Text"].base_style = normal
    title = document.styles["Title"]
    title.font.size = Pt(36)
    title.font.bold = True
    title.paragraph_format.space_before = Pt(100)
    for name in ("Title", "Subtitle"):
        for border in document.styles[name]._element.xpath("./w:pPr/w:pBdr"):
            border.getparent().remove(border)
    document.styles["Subtitle"].font.size = Pt(19)
    document.styles["Heading 2"].font.size = Pt(15)
    if revised:
        document.styles["Heading 2"].paragraph_format.space_before = Pt(10)
    document.styles["Caption"].font.size = Pt(9)
    footer = section.footer.paragraphs[0]
    footer.add_run("AquaClima 2.0  ·  Relatório científico                                             ").font.size = Pt(8)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    document.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", help="Commit completo das fontes do Ciclo 06")
    revision = parser.parse_args().revision
    if revision and not re.fullmatch(r"[0-9a-f]{40}", revision):
        parser.error("Informe o SHA-1 completo do commit de fontes")
    source = Path("docs/ciclo06") if revision else SOURCE
    output = Path("build/cycle06/materiais") if revision else OUTPUT
    markdown = (source / "relatorio.md").read_text(encoding="utf-8")
    if revision:
        markdown = markdown.replace("@COMMIT_CICLO06@", revision)
    output.mkdir(parents=True, exist_ok=True)
    reference = output / "referencia-a4.docx"
    report = output / "relatorio-cientifico.docx"
    template(reference, revised=bool(revision))
    subprocess.run(["pandoc", "--from", "markdown+implicit_figures", "--reference-doc", str(reference),
                    "--resource-path", str(source), "--output", str(report)], input=markdown.encode("utf-8"), check=True)
    document = Document(report)
    document.core_properties.title = "AquaClima 2.0"
    document.core_properties.subject = "Observação da vegetação irrigada em São Marcos e Guadalupe"
    document.core_properties.author = "Randerson Sousa de Sá Nunes"
    next(p for p in document.paragraphs if p.text == "Resumo").paragraph_format.page_break_before = True
    widths = [(48, 57, 69), (39, 55, 80), (71, 49, 54)]
    if revision:
        widths.extend([(26, 44, 21, 20, 21, 20, 22), (36, 29, 32, 46, 31)])
        for p in document.paragraphs:
            if p.text == "Limitações":
                p.paragraph_format.page_break_before = True
            if p.style.name == "Compact":
                p.paragraph_format.keep_together = True
    else:
        widths.append((53, 18, 19, 29, 29, 26))
    for original, allocation in zip(document.tables, widths, strict=True):
        values = [[cell.text for cell in row.cells] for row in original.rows]
        table = document.add_table(rows=len(values), cols=len(allocation))
        original._tbl.addprevious(table._tbl)
        original._tbl.getparent().remove(original._tbl)
        table.autofit = False
        width = table._tbl.tblPr.find(qn("w:tblW"))
        width.set(qn("w:type"), "dxa")
        width.set(qn("w:w"), str(Mm(sum(allocation)).twips))
        for column, size in zip(table.columns, allocation, strict=True):
            column.width = Mm(size)
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            border = OxmlElement(f"w:{edge}")
            for key, value in (("val", "single"), ("sz", "6"), ("color", "D9D9D9")):
                border.set(qn(f"w:{key}"), value)
            borders.append(border)
        table._tbl.tblPr.append(borders)
        for index, row in enumerate(table.rows):
            row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            if index == 0:
                row._tr.trPr.append(OxmlElement("w:tblHeader"))
            for cell, size, value in zip(row.cells, allocation, values[index], strict=True):
                cell.width = Mm(size)
                cell.text = value
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                shading = OxmlElement("w:shd")
                shading.set(qn("w:fill"), "163F4C" if index == 0 else "FFFFFF" if index % 2 else "F2F6F7")
                cell._tc.get_or_add_tcPr().append(shading)
                for paragraph in cell.paragraphs:
                    if revision and values[0][0] == "Mês em 2026" and index < len(values) - 1:
                        paragraph.paragraph_format.keep_with_next = True
                    paragraph.paragraph_format.space_after = Pt(2 if revision else 3)
                    paragraph.paragraph_format.space_before = Pt(2 if revision else 3)
                    for run in paragraph.runs:
                        run.font.size = Pt(9.5)
                        if index == 0:
                            run.font.color.rgb = RGBColor(255,255,255)
                            run.bold = True
    document.save(report)
    print(report)


if __name__ == "__main__":
    main()
