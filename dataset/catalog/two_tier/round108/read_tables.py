"""Read original supplementary DOCX files, with no execution of embedded code."""
import argparse
import io
import json
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
W="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def examine(data,expected):
    if len(data)!=expected['read_bytes'] or sha256(data).hexdigest()!=expected['sha256']:
        raise ValueError("File size or SHA-256 mismatch")
    with ZipFile(io.BytesIO(data)) as z:
        names=z.namelist()
        if names.count('word/document.xml')!=1 or z.getinfo('word/document.xml').file_size>2_000_000:
            raise ValueError('Unexpected DOCX structure')
        root=ET.fromstring(z.read('word/document.xml'))
    text=''.join(t.text or '' for t in root.iter(W+'t')).lower()
    rows=[[len(r.findall(W+'tc')) for r in t.findall(W+'tr')] for t in root.iter(W+'tbl')]
    return dict(row_counts=[len(t)for t in rows],cells_per_row=rows,
                mentions_ahi='ahi'in text,mentions_tasc='tasc'in text,
                embedded_media=sum(n.startswith(('word/embeddings/','word/media/'))for n in names),
                mentions_ess='ess≥' in text.replace(' ','') or 'ess ≥' in text,
                mentions_confusion_matrix='confusionmatrix'in text.replace(' ',''))


def main():
    parser=argparse.ArgumentParser()
    files=json.loads((HERE/'downloads.json').read_bytes())
    parser.add_argument('key',choices=files)
    parser.add_argument('file',type=Path)
    args=parser.parse_args()
    print(json.dumps(examine(args.file.read_bytes(),files[args.key]),indent=2))


if __name__=='__main__':
    main()
