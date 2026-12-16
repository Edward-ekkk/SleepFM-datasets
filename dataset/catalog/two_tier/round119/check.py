"""Verify the three published supplementary files without exporting patient rows."""
from pathlib import Path
import io
import json
import hashlib
import zipfile
import xml.etree.ElementTree as ET
import re

BASE = Path(__file__).resolve().parent


def inspect(b, name):
    with zipfile.ZipFile(io.BytesIO(b)) as archive:
        if sum(m.file_size for m in archive.infolist()) >= 20000000 or archive.testzip() is not None:
            raise ValueError('Unexpected archive')
        if name.endswith('.docx'):
            doc = ET.fromstring(archive.read('word/document.xml'))
            tables = doc.findall('.//{*}tbl')
            return dict(tables=len(tables), shapes=[[len(t.findall('{*}tr')),
                        len(t.find('{*}tr').findall('{*}tc'))] for t in tables])
        import openpyxl
        book = openpyxl.load_workbook(io.BytesIO(b), data_only=True, read_only=True, keep_links=False)
        try:
            features = dict(shapes=[])
            for sheet in book.worksheets:
                rows = sheet.values
                head = next(rows)
                features['shapes'].append(dict(nonempty_rows_after_first=sum(
                    any(v is not None for v in row) for row in rows), cols=len(head), potential_headers=[
                    str(t)[:60] for t in head if isinstance(t, str) and re.search(
                    'AHI|RDI|ODI|SpO2|airflow|position|sleep|TST|respiratory|apnoea|Oxygen', t, re.I)]))
            return features
        finally:
            book.close()


def main():
    import requests
    if not __debug__:
        raise RuntimeError('Enable assertions')
    entries = json.loads((BASE / 'attachments.json').read_bytes())
    for r in entries:
        assert r['download_url'] == 'https://ndownloader.figshare.com/files/' + str(r['id'])
        resp = requests.get(r['download_url'], timeout=(10, 35))
        resp.raise_for_status()
        b = resp.content
        assert len(b) == r['size'] and hashlib.md5(b).hexdigest() == r['computed_md5'] == r['supplied_md5']
        assert hashlib.sha256(b).hexdigest() == r['sha256']
        assert inspect(b, r['name']) == r['features']
        print(r['id'], 'OK')


if __name__ == '__main__':
    main()
