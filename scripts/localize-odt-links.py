"""Fix links between documents in .odt files so they work after PDF export.

1. LibreOffice rewrites relative links when it saves a converted file into a
   different folder (e.g. "../../fodt/SAB/Other.odt"). All documents of one
   product end up in the same folder, so links are reduced to the file name.
   Inside an .odt, relative links are resolved as if the .odt were a folder,
   so a file next to it is written "../Name.odt".

2. Crowdin saves translations with a two-letter language suffix, e.g.
       Scripture-App-Builder-02-Building-Apps-es.odt
   but the links inside still use the English file names, e.g.
       ../Scripture-App-Builder-11-Reference.odt#ref-security
   Such links become ../Scripture-App-Builder-11-Reference-es.odt#ref-security
   when that translated file exists next to the document, so the PDF export
   (ConvertOOoTargetToPDFTarget) links to the translated PDF.

Usage: python3 scripts/localize-odt-links.py FILE.odt [...]
"""
import os
import re
import sys
import zipfile

HREF = re.compile(r'xlink:href="([^"#:]+?)\.f?odt([#"])')


def localize(path):
    directory, base = os.path.split(path)
    m = re.search(r'(-[a-z]{2})\.odt$', base)
    suffix = m.group(1) if m else None

    def repl(match):
        name, end = match.groups()
        name = name.rsplit('/', 1)[-1]
        if suffix and not name.endswith(suffix) and os.path.exists(os.path.join(directory, name + suffix + '.odt')):
            name += suffix
        return f'xlink:href="../{name}.odt{end}'

    with zipfile.ZipFile(path) as z:
        entries = [(info, z.read(info.filename)) for info in z.infolist()]

    changed = 0
    out = []
    for info, data in entries:
        if info.filename == 'content.xml':
            text = data.decode('utf-8')
            new = HREF.sub(repl, text)
            changed = sum(1 for a, b in zip(HREF.findall(text), HREF.findall(new)) if a != b)
            data = new.encode('utf-8')
        out.append((info, data))

    if changed:
        tmp = path + '.tmp'
        # Keep entry order and compression (mimetype must stay first and stored).
        with zipfile.ZipFile(tmp, 'w') as z:
            for info, data in out:
                z.writestr(info, data)
        os.replace(tmp, path)
    print(f'{path}: {changed} links fixed')


for p in sys.argv[1:]:
    localize(p)
