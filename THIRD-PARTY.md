# Third-Party Credits

Study Assistant is licensed under the [GNU Affero General Public License, version 3](LICENSE) (AGPL-3.0). It is built on the open-source software below. The licenses are those the installed
packages declare in their own metadata (versions: the ones the release was built with); each package's own license text ships with it.

| Software | Version | License | Used for |
|---|---|---|---|
| [PySide6](https://doc.qt.io/qtforpython-6/) (Qt) | 6.12.0 | LGPL-3.0 (Qt for Python and Qt itself; some Qt parts are GPL or commercial and are not used) | the whole interface: windows, the PDF reader, the web views |
| [PyMuPDF](https://github.com/pymupdf/pymupdf) | 2.1 | AGPL-3.0 (or a commercial license from Artifex) | reading and rendering PDFs |
| [pypdf](https://github.com/py-pdf/pypdf) | 6.21.4 | BSD-3-Clause | PDF text and outlines |
| [Pillow](https://python-pillow.org) | 13.0.0 | MIT-CMU | images and covers |
| [pillow-heif](https://github.com/bigcat88/pillow_heif) | 1.8.1 | BSD-3-Clause for its code; its binary wheels also carry libheif and libde265 (LGPL-3.0) and x265 (GPL-2.0) | HEIC photos |
| [Quicksand](https://github.com/andrew-paglinawan/QuicksandFamily) | 3.x | SIL Open Font License 1.1 (Copyright The Quicksand Project Authors) | the text font of every page (`qtui/fonts/Quicksand-*.ttf`, instances of the variable font; `QuicksandVF.ttf` for the web pages) |
| [Atkinson Hyperlegible](https://github.com/googlefonts/atkinson-hyperlegible) | 2020 | SIL Open Font License 1.1 (Copyright Braille Institute of America, Inc.) | a font style of Settings (`qtui/fonts/AtkinsonHyperlegible-*.ttf`) |
| [Source Sans Pro](https://github.com/adobe-fonts/source-sans) | 2.x | SIL Open Font License 1.1 (Copyright Adobe) | the font of the earlier interface, kept as the next font of the list (`qtui/fonts/SourceSansPro-*.otf`) |
| [tzdata](https://github.com/python/tzdata) | 2026.6 | Apache-2.0 | time zones (Windows) |
| [three.js](https://threejs.org) r128 | r128 | MIT | the 3D parts of study guides (a copy in `study/vendor/`) |
| [PyInstaller](https://pyinstaller.org) | 6.22.3 | GPL-2.0-or-later with a special exception that allows using it to build and distribute any program | builds the Windows app (a build tool; its bootloader is in the exe) |
| [MathJax](https://www.mathjax.org) 3.2.2 | 3.2.2 | Apache-2.0 | math in notes: not bundled, loaded from the jsDelivr CDN when a note with math is opened |

## The phone app (`mobile/`)

The Android app in `mobile/` carries its own copies of these (in `mobile/www/lib/`, each with its license file), so it works offline:

| Software | Version | License | Used for |
|---|---|---|---|
| [pdf.js](https://mozilla.github.io/pdf.js/) | 4.10.38 | Apache-2.0 | the PDF reader of the phone |
| [MathJax](https://www.mathjax.org) | 3.2.2 | Apache-2.0 | math in notes and quizzes on the phone (bundled, not loaded from a CDN) |
| [fflate](https://github.com/101arrowz/fflate) | 0.8 | MIT | reading the export zip on the phone |
| [Capacitor](https://capacitorjs.com) | 9 | MIT | wraps the web app as an Android app (a build dependency, installed by `npm install`) |
| Quicksand, Atkinson Hyperlegible, Source Sans Pro | as above | SIL Open Font License 1.1 | the fonts of the phone app (`mobile/www/lib/fonts/`) |

## A point still to settle

The pillow-heif binary wheels list x265 as GPL-2.0 (see the `LICENSES_bundled.txt` that comes with the package). GPL-2.0-only and AGPL-3.0 are generally treated as incompatible unless the GPL-2.0 code also allows "or later" (this is not legal advice, and the notice does not say which applies). Until this is settled
(for example by confirming the x265 terms of that wheel, or by building without HEIC support), the HEIC photo import is the only part that depends on it.

## Your files

The license covers the program. The files you import, and the notes, grades and settings the program keeps for you, are yours and are not covered by it.
