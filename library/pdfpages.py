"""How an html page is laid out on paper when it is saved as a PDF (pure: no Qt). Portrait and landscape are one page a sheet; "side" is a landscape sheet
with two pages side by side: the page is first written on half sheets (so the text keeps its size), then `side_by_side` puts two of them on each sheet."""
import warnings

LAYOUTS = [("portrait", "Portrait"), ("landscape", "Landscape"), ("side", "Landscape, Two Pages Side by Side")]
KEYS = [k for k, _ in LAYOUTS]
LETTER_MM = (215.9, 279.4)                                                # width and height of an upright Letter sheet
HALF_MM = (LETTER_MM[1] / 2, LETTER_MM[0])                                 # one half of the sheet lying on its side


def layout(key):
    """A known layout key (Portrait when it is not one)."""
    return key if key in KEYS else "portrait"


def side_by_side(source, dest):
    """Write `dest`: the pages of the PDF `source` two on each sheet, left then right; the sheet is as high as a page and twice as wide. Returns the number of sheets."""
    warnings.filterwarnings("ignore", category=FutureWarning)
    try:
        import pymupdf
    except ImportError:                                                   # older PyMuPDF versions expose it as fitz
        import fitz as pymupdf
    src = pymupdf.open(str(source))
    out = pymupdf.open()
    try:
        for i in range(0, len(src), 2):
            w, h = src[i].rect.width, src[i].rect.height
            sheet = out.new_page(width=2 * w, height=h)
            sheet.show_pdf_page(pymupdf.Rect(0, 0, w, h), src, i)
            if i + 1 < len(src):
                sheet.show_pdf_page(pymupdf.Rect(w, 0, 2 * w, h), src, i + 1)
        count = len(out)
        out.save(str(dest), garbage=3, deflate=True)
    finally:
        out.close()
        src.close()
    return count
