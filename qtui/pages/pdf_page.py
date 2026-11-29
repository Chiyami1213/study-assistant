"""A PDF of the Library, read natively (`qtui/pdfreader.py`): the view a kind of file first opens in (homework and exam files scroll, the others show one page), and drawing on homework and exam files."""
from library.browse import EXAM_GROUP, HW_GROUP
from qtui.pdfreader import PdfReader

DRAWABLE = HW_GROUP + EXAM_GROUP


class PdfPage(PdfReader):
    def open(self, book, page=1, marks=None, view=None):
        drawable = book["kind"] in DRAWABLE and book["pdf_path"].lower().endswith(".pdf")
        super().open(book, page, marks=marks, drawable=drawable, view=view or ("scroll" if book["kind"] in DRAWABLE else "page"))
