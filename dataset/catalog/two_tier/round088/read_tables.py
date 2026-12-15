"""Verify the publisher DOCX attachments in memory and display their aggregate tables."""
import io
import json
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import requests

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def read_tables(source):
    if not source['url'].startswith('https://pmc-oa-opendata.s3.amazonaws.com/'):
        raise ValueError('Unexpected attachment host')
    r = requests.get(source['url'], timeout=(12, 35))
    r.raise_for_status()
    if len(r.content) != source['bytes'] or sha256(r.content).hexdigest() != source['sha256_complete']:
        raise ValueError('The published file differs from the checked version')
    with ZipFile(io.BytesIO(r.content)) as archive:
        doc = ElementTree.fromstring(archive.read('word/document.xml'))
    def content(cell):
        return ''.join(t.text or '' for t in cell.iter(W+'t'))
    tables = [[[content(c) for c in row.findall(W+'tc')] for row in table.findall(W+'tr')]
              for table in doc.iter(W+'tbl')]
    if list(map(len,tables)) != source['table_rows']:
        raise ValueError('Unexpected table structure')
    return tables


if __name__ == '__main__':
    for source in json.loads(Path(__file__).with_name('discovery.json').read_bytes())['attachments']:
        print(source['source_id'], json.dumps(read_tables(source), ensure_ascii=True))
