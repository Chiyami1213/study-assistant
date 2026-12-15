"""The page layouts of Save as PDF: two pages side by side on a sheet."""
import pymupdf

from core import settings
from library import pdfpages


def test_two_pages_go_side_by_side_on_each_sheet_and_an_odd_last_page_stands_alone(tmp_path):
    src = tmp_path / "pages.pdf"
    doc = pymupdf.open()
    for n in range(3):
        doc.new_page(width=396, height=612).insert_text((40, 80), f"page {n + 1}")
    doc.save(str(src))
    doc.close()
    out = tmp_path / "sheets.pdf"
    assert pdfpages.side_by_side(src, out) == 2
    with pymupdf.open(str(out)) as sheets:
        assert (round(sheets[0].rect.width), round(sheets[0].rect.height)) == (792, 612)
        words = {w[4]: w[0] for w in sheets[0].get_text("words") if w[4].isdigit()}
        assert words["1"] < 396 < words["2"]                              # left, then right
        assert "3" in sheets[1].get_text() and "2" not in sheets[1].get_text()


def test_the_layout_of_the_last_pdf_is_remembered(fresh_data):
    assert settings.get_pdf_layout() == "portrait" and pdfpages.layout("nonsense") == "portrait"
    settings.set_pdf_layout("side")
    assert settings.get_pdf_layout() == "side"
    assert [label for _k, label in pdfpages.LAYOUTS] == ["Portrait", "Landscape", "Landscape, Two Pages Side by Side"]
