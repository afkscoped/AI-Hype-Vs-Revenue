import csv,json
from pathlib import Path
docs=Path('research')
base={r['doi'].lower():r for r in csv.DictReader((docs/'source_verification_log.csv').open(encoding='utf-8',newline=''))}
notes=json.loads((docs/'literature_notes.json').read_bytes())
for row in notes:
    doi=row[0].lower()
    assert doi in base and base[doi]['verification_status']=='DOI metadata verified'
base['10.1111/j.1540-6261.1970.tb00518.x']['authors']='Eugene F. Fama'
base['10.1111/j.1540-6261.1970.tb00518.x']['title']='Efficient Capital Markets: A Review of Theory and Empirical Work'
base['10.1016/0304-405x(91)90032-f']['authors']='Ekkehart Boehmer and Jim Musumeci and Annette B. Poulsen'
base['10.1093/rfs/hhm079']['year']='2008'
fields=['research_question','dataset','geography','method','findings','limitations','relationship','verification_status','full_text']
common=['title','authors','year','venue','doi','url']
out=[]
for doi,*info in notes:
    record=base[doi.lower()]
    item={key:record.get(key,'') for key in common}
    item['title']=' '.join(item['title'].split())
    item['url']='https://doi.org/'+doi
    out.append(item|dict(zip(fields,info)))
for item in json.loads((docs/'additional_references.json').read_bytes()):
    out.append({k:item.get(k,'') for k in common}|dict(zip(fields,item['values'])))
with (docs/'literature_matrix.csv').open('w',encoding='utf-8',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=common+fields)
    writer.writeheader()
    writer.writerows(out)
lines=[]
for i,item in enumerate(out,1):
    def bib(key):
        value=str(item[key]).replace('&','\\&')
        return '{'+value+'}'
    tag='article' if item['doi'] else 'misc'
    venue='journal' if item['doi'] else 'howpublished'
    fields_bib=[('title','{'+bib('title')+'}'),('author',bib('authors')),('year',bib('year')),(venue,bib('venue')),('url',bib('url'))]
    if item['doi']:
        fields_bib.append(('doi',bib('doi')))
    lines.append('@'+tag+'{ledger'+str(i)+',\n'+',\n'.join('  '+k+' = '+v for k,v in fields_bib)+'\n}\n')
(docs/'references.bib').write_text('\n'.join(lines),encoding='utf-8')
