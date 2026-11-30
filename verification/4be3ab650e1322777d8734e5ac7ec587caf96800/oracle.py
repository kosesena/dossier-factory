"""Independent S1 Appendix A oracle. Uses only Python standard library.

Inputs are corpus prose/research excerpts or externally observed served text.
No implementation imports, Facts labels, or supplied support key are used.
"""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

PHRASES = {
    'legal_name': ['legal name', 'registered name', 'registered as', 'registered company', 'legal entity', 'name of record'],
    'hq_city': ['headquartered in', 'headquarters in', 'head office in', 'based in', 'registered office in', 'registered seat in'],
    'ceo': ['chief executive officer', 'chief executive', 'CEO'],
    'founded_year': ['founded', 'founding', 'established', 'incorporated'],
    'headcount_range': ['employs', 'employees', 'staff', 'people', 'headcount', 'workforce'],
    'funding_total': ['raised', 'funding', 'invested', 'investment'],
}
NEGATIONS = ['in talks to', 'plans to', 'planning to', 'wants to', 'expects to', 'hopes to', 'aims to', 'seeking', 'could', 'would', 'might', 'reportedly', 'rumoured', 'former', 'formerly', 'will become', 'not']
SUFFIXES = ['Inc.', 'Corp.', 'LLC', 'LLP', 'L.P.', 'Ltd', 'Limited', 'Pty Ltd', 'plc', 'PLC', 'GmbH', 'AG', 'KG', 'SE', 'AS', 'A/S', 'ASA', 'AB', 'Oy', 'Oyj', 'B.V.', 'N.V.', 'S.A.', 'S.A.S.', 'S.L.', 'S.r.l.', 'S.p.A.', 's.r.o.', 'a.s.', 'K.K.']
BINS = [(10,'1-10'), (50,'11-50'), (200,'51-200'), (500,'201-500'), (1000,'501-1000'), (5000,'1001-5000'), (10000,'5001-10000')]
ALNUM = r'[^\W_]'
NUM = r'(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?'
SCALE = {'':1, 'k':1000, 'thousand':1000, 'm':1000000, 'mn':1000000, 'million':1000000, 'bn':1000000000, 'billion':1000000000}
AMOUNTS = re.compile(r'(?<!'+ALNUM+r')(?<![0-9][,.])(?:(?:US\$|USD|\$) ?(?P<a>'+NUM+r')(?P<s>mn|bn|k|m| thousand| million| billion)?|(?P<b>'+NUM+r')(?P<t> thousand| million| billion)? (?:US )?dollars)(?!'+ALNUM+r'|[,.][0-9])',re.I)

def collapse(text):
    return ' '.join(text.split())

def whole(phrase):
    return re.compile(r'(?<!'+ALNUM+r')'+re.escape(phrase)+r'(?!'+ALNUM+r')',re.I)

def sentences(text):
    result=[]
    for line in text.splitlines():
        start=0
        protected=set()
        for suffix in SUFFIXES:
            if not suffix.endswith('.'):
                continue
            for m in re.finditer(r'(?<!'+ALNUM+r')'+re.escape(suffix)+r'(?!'+ALNUM+r')',line):
                protected.add(m.end()-1)
        for m in re.finditer(r'[.!?]["”’)]*(?=\s)',line):
            if m.start() in protected:
                continue
            if line[start:m.end()].strip():
                result.append(line[start:m.end()].strip())
            start=m.end()
        if line[start:].strip():
            result.append(line[start:].strip())
    return result

def prose(text):
    lines=text.splitlines()
    if lines and re.match(r'^[^\W\d_]+(?:-[^\W\d_]+)*:',lines[0]):
        name=lines[0].split(':',1)[0]
        if all(capitalized(x) for x in name.split('-')):
            for i,line in enumerate(lines):
                if not line.strip():
                    return '\n'.join(lines[i+1:])
            return ''
    return text

def capitalized(word):
    return len(word)>=2 and word[0].isupper() and all(c.islower() for c in word[1:])

def words(text, upper=False):
    return [m for m in re.finditer(r'(?<!'+ALNUM+r')[^\W\d_]+(?!'+ALNUM+r')',text)
            if capitalized(m.group()) or (upper and len(m.group())>=2 and m.group().isupper())]

def runs(text, separators=(' ',)):
    result=[]
    for m in words(text):
        if result and text[result[-1][-1].end():m.start()] in separators:
            result[-1].append(m)
        else:
            result.append([m])
    return result

def values(domain,field,text):
    name=domain.split('.')[0].replace('-',' ')
    amounts=list(AMOUNTS.finditer(text))
    if field=='funding_total':
        out=[]
        for m in amounts:
            amount=Decimal((m['a'] or m['b']).replace(',',''))*SCALE[(m['s'] or m['t'] or '').strip().lower()]
            if amount==amount.to_integral_value():
                out.append(int(amount))
        return out
    if field in ('founded_year','headcount_range'):
        out=[]
        for m in re.finditer(r'[0-9]+(?:[,.][0-9]+)*',text):
            if any(a.start()<=m.start()<a.end() for a in amounts):
                continue
            if m.start() and text[m.start()-1].isalnum() or m.end()<len(text) and text[m.end()].isalnum():
                continue
            raw=m.group()
            if not re.fullmatch(NUM,raw) or '.' in raw:
                continue
            n=int(raw.replace(',',''))
            if field=='founded_year' and len(raw)==4 and 1800<=n<=2099:
                out.append(n)
            elif field=='headcount_range' and n>=1:
                out.append(next((label for ceiling,label in BINS if n<=ceiling),'10001+'))
        return out
    if field=='legal_name':
        out=[]
        for m in re.finditer(r'(?<!'+ALNUM+r')(?:'+re.escape(domain)+'|'+re.escape(name)+r')(?!'+ALNUM+r')',text,re.I):
            endings=[]
            for suffix in SUFFIXES:
                for end in re.finditer(r',? '+re.escape(suffix)+r'(?!'+ALNUM+r')',text[m.end():]):
                    middle=text[m.end():m.end()+end.start()]
                    if not middle or (middle.startswith(' ') and all(capitalized(w) or len(w)>=2 and w.isupper() for w in middle[1:].split(' '))):
                        endings.append(m.end()+end.end())
            if endings:
                out.append(text[m.start():min(endings)])
        return out
    if field=='hq_city':
        out=[]
        for phrase in PHRASES[field]:
            for m in whole(phrase).finditer(text):
                if text[m.end():m.end()+1]!=' ':
                    continue
                tail=text[m.end()+1:]
                rr=runs(tail,(' ','-'))
                if rr and rr[0][0].start()==0:
                    out.append(tail[:rr[0][-1].end()])
        return out
    if field=='ceo':
        # Removed occurrences separate adjacent words instead of joining them.
        reduced=whole(name).sub('|',text)
        for phrase in PHRASES[field]:
            reduced=whole(phrase).sub('|',reduced)
        return [reduced[r[0].start():r[-1].end()] for r in runs(reduced) if 2<=len(r)<=3]
    raise ValueError(field)

def supported(domain,field,excerpt):
    text=collapse(excerpt)
    if len(sentences(text))!=1:
        return None
    if not any(whole(n).search(text) for n in (domain,domain.split('.')[0].replace('-',' '))):
        return None
    if not any(whole(p).search(text) for p in PHRASES[field]) or any(whole(p).search(text) for p in NEGATIONS):
        return None
    found=values(domain,field,text)
    return found[0] if found and all(v==found[0] for v in found) else None

def corpus_oracle(directory,epoch=0):
    output={'epoch':epoch,'files':{},'companies':{}}
    for path in sorted(Path(directory).glob('*.test.json')):
        output['files'][path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
        company=json.loads(path.read_text())
        domain=company['domain']
        candidates=[]
        for page in company['pages']:
            if epoch in page['epochs'] and page.get('searchable',True):
                candidates.extend((page['url'],s,'page') for s in sentences(page.get('static_text',page['text'])))
        for claim in company.get('research',{}).get('nimble',{}).get(str(epoch),[]):
            if supported(domain,claim['field'],claim['excerpt'])==claim['value']:
                candidates.append((claim['url'],claim['excerpt'],'research'))
        evidence={f:[] for f in PHRASES}
        for url,sentence,source in candidates:
            for field in PHRASES:
                value=supported(domain,field,sentence)
                if value is not None and 1<=len(collapse(sentence))<=500:
                    row={'value':value,'url':url,'excerpt':collapse(sentence),'source':source}
                    if row not in evidence[field]:
                        evidence[field].append(row)
        output['companies'][domain]=evidence
    traits=Path(directory)/'traits.json'
    if traits.exists():
        output['files'][traits.name]=hashlib.sha256(traits.read_bytes()).hexdigest()
    return output

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('corpus')
    parser.add_argument('--epoch',type=int,default=0)
    parser.add_argument('--out',required=True)
    args=parser.parse_args()
    result=corpus_oracle(args.corpus,args.epoch)
    Path(args.out).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    for domain,fields in result['companies'].items():
        print(domain,json.dumps({f:list(dict.fromkeys(x['value'] for x in rows)) for f,rows in fields.items()},ensure_ascii=False))
