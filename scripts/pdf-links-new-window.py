"""Make links to other PDFs open in a new window instead of replacing the current one.

LibreOffice's PDF export ignores a link's target frame (e.g. _blank), so links
to another document (GoToR actions) replace the open PDF in viewers such as
Acrobat. This sets the /NewWindow flag on those links after export.

Usage: python3 scripts/pdf-links-new-window.py FILE.pdf [...]
Requires pypdf.
"""
import sys

from pypdf import PdfReader, PdfWriter
from pypdf.generic import BooleanObject, NameObject


def set_new_window(path):
    writer = PdfWriter(clone_from=PdfReader(path))
    changed = 0
    for page in writer.pages:
        for annot in page.get('/Annots') or []:
            action = annot.get_object().get('/A')
            if action is None:
                continue
            action = action.get_object()
            if action.get('/S') == '/GoToR' and action.get('/NewWindow') != True:  # noqa: E712 (pypdf BooleanObject)
                action[NameObject('/NewWindow')] = BooleanObject(True)
                changed += 1
    if changed:
        with open(path, 'wb') as f:
            writer.write(f)
    print(f'{path}: {changed} links set to open in a new window')


for p in sys.argv[1:]:
    set_new_window(p)
