"""Eight-field independent browser support, lineage, selection and external cost."""
import argparse
from api_review import Stage2Review
from lineage_oracle import FIELDS,choose,Standing,investor_support,origin
from temporal_oracle import executive_support
from temporal_review import canonical
from selection_oracle import timestamp,value_key
from support_oracle import supported,collapse,prose

def ident(c):return (c.get('title'),value_key(c['value']),c['url'])
class Stage4Review(Stage2Review):
    def __init__(self,args):
        super().__init__(args)
        self.expected['companies']={d:c['fields'] for d,c in self.expected['companies'].items()}
    def citation_checks(self,domain,dossier,calls):
        self.wire=self.audit();self.candidate_count=0;correct=0
        browser=[(call['provider'],s) for call in self.wire for s in call.get('browser_texts',[])]
        served_pages={s['url']:s['text'] for call in calls if call['method']=='extract' for s in call.get('served',[])}
        served_pages.update({s['url']:s['text'] for _,s in browser})
        self.record('S4 Investors',domain+' eight fields in order',list(dossier['fields'])==FIELDS)
        for field in FIELDS:
            actual=dossier['fields'][field];wanted=self.expected['companies'][domain][field]
            got=actual['candidates'];target={ident(c):c for c in wanted['candidates']}
            complete=set(map(ident,got))==set(target) and len(set(map(ident,got)))==len(got)
            self.record('Corpus coverage; classify observed discovery/budget',domain+'/'+field+' candidate coverage',complete,[ident(c) for c in got],list(target))
            valid=True
            for c in got:
                exp=target.get(ident(c));excerpt=c['excerpt']
                if field=='investors':support=c['value'] in investor_support(domain,excerpt)
                elif field=='executives':support=executive_support(domain,c['title'],excerpt)==c['value']
                else:support=supported(domain,field,excerpt)==c['value']
                source=any(p==c['provider'] and s['url']==c['url'] and collapse(excerpt) in collapse(prose(s['text'])) for p,s in browser)
                ok=exp is not None and support and source and 1<=len(excerpt)<=500
                self.record('S4 Investors / S2 browser evidence',domain+'/'+field+' supported browser candidate',ok,c)
                if exp:
                    meta=c['kind']==exp['kind'] and timestamp(c['published_at'])==timestamp(exp['published_at']) and c['true_from']==exp['true_from']
                    expected_origin,_=origin(domain,c['url'],served_pages)
                    self.record('S4 lineage',domain+'/'+field+' actual served origin',c['origin']==expected_origin,{'actual':c['origin'],'expected':expected_origin})
                    self.record('S2/S3 metadata',domain+'/'+field+' kind/publication/effective',meta)
                    self.record('D2-2',domain+'/'+field+' first supporting sentence',collapse(excerpt)==exp['excerpt'])
                    ok &= meta and c['origin']==expected_origin and collapse(excerpt)==exp['excerpt']
                self.record('S3 times',domain+'/'+field+' initial learned/retrieved',timestamp(c['learned_at'])==timestamp(dossier['researched_at'])==timestamp(c['retrieved_at']))
                self.candidate_count+=int(ok);valid &= ok
            recomputed=Standing().add(field,choose([{'field':field,**c} for c in got],field),dossier['researched_at'])
            recomputed['learned_at']=dossier['researched_at'] if recomputed['value'] is not None else None
            ranking=canonical(recomputed)==canonical(actual)
            self.record('S4 selection/origins/corroboration',domain+'/'+field+' independent field',ranking)
            # Quality numerator is selected value correctness, independent of full
            # candidate coverage (which is separately reported and remains required).
            value_ok=canonical(actual['value'])==canonical(wanted['value'])
            self.record('Corpus selected outcome',domain+'/'+field+' expected selected value',value_ok,actual['value'],wanted['value'])
            correct+=int(valid and ranking and value_ok and actual['value'] is not None)
        for call in calls:
            if call['method']=='research':self.record('S4/S3 research schema',domain+' asks only six',set(call['fields'])==set(FIELDS[:6]))
        return correct

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('service','mock','audit','expected','out','sha'):parser.add_argument('--'+name,required=True)
    parser.add_argument('--sections',default='corpus');args=parser.parse_args()
    assert len(args.sha)==40
    r=Stage4Review(args)
    try:
        for section in args.sections.split(','):getattr(r,section)()
    finally:r.save()
