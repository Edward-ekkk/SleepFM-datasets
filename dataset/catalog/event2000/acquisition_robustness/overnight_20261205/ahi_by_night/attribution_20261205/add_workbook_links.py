"""Attach fixed native source hyperlinks without touching workbook calculations."""
from collections import defaultdict
import json
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
M='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
P='http://schemas.openxmlformats.org/package/2006/relationships'
ET.register_namespace('',M)
ET.register_namespace('r',R)

def main():
    path=HERE/'AHI_ACC差距核查.xlsx'
    with ZipFile(path) as z:parts={n:z.read(n) for n in z.namelist()}
    wb=ET.fromstring(parts['xl/workbook.xml'])
    wr=ET.fromstring(parts['xl/_rels/workbook.xml.rels'])
    targets={n.get('Id'):n.get('Target') for n in wr}
    sheet_paths={n.get('name'):urljoin('xl/workbook.xml',targets[n.get('{'+R+'}id')]).lstrip('/')
                 for n in wb.find('{'+M+'}sheets')}
    links=defaultdict(list)
    for row in json.loads((HERE/'workbook_hyperlinks.json').read_text(encoding='utf-8')):links[row['sheet']].append(row)
    for name,rows in links.items():
        sp=sheet_paths[name]; root=ET.fromstring(parts[sp]); pp=Path(sp)
        relpath=(pp.parent/'_rels'/(pp.name+'.rels')).as_posix()
        rels=ET.fromstring(parts[relpath]) if relpath in parts else ET.Element('{'+P+'}Relationships')
        ids={n.get('Id') for n in rels}
        hs=root.find('{'+M+'}hyperlinks')
        if hs is None:
            hs=ET.Element('{'+M+'}hyperlinks')
            predecessors={'sheetPr','dimension','sheetViews','sheetFormatPr','cols','sheetData','sheetCalcPr','sheetProtection','protectedRanges','scenarios','autoFilter','sortState','dataConsolidate','customSheetViews','mergeCells','phoneticPr','conditionalFormatting','dataValidations'}
            at=next((i for i,n in enumerate(root) if n.tag.split('}')[-1] not in predecessors),len(root))
            root.insert(at,hs)
        for row in rows:
            assert row['url'].startswith('https://github.com/Edward-ekkk/SleepFM-datasets/'),row
            i=1
            while 'source'+str(i) in ids:i+=1
            rid='source'+str(i);ids.add(rid)
            ET.SubElement(rels,'{'+P+'}Relationship',Id=rid,Type=R+'/hyperlink',Target=row['url'],TargetMode='External')
            ET.SubElement(hs,'{'+M+'}hyperlink',ref=row['cell'],attrib={'{'+R+'}id':rid})
        parts[sp]=ET.tostring(root,encoding='utf-8',xml_declaration=True)
        parts[relpath]=ET.tostring(rels,encoding='utf-8',xml_declaration=True)
    temporary=path.with_suffix('.pending.xlsx')
    with ZipFile(temporary,'w',ZIP_DEFLATED) as z:
        for name,content in parts.items():z.writestr(name,content)
    temporary.replace(path)
    print(json.dumps({'native_hyperlinks':sum(map(len,links.values()))}))

if __name__=='__main__':main()
