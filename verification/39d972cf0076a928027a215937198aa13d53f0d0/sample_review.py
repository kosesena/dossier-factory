"""S3 browser evidence/metadata/selection checks on frozen sample expectations."""
import argparse
import json
from api_review import Stage2Review
from temporal_oracle import FIELDS,choose,executive_support
from temporal_review import canonical
from selection_oracle import timestamp,value_key
from support_oracle import supported,collapse,prose

def candidate_id(c):return (c.get('title'),value_key(c['value']),c['url'])

class Stage3Review(Stage2Review):
    def __init__(self,args):
        super().__init__(args)
        self.expected['companies']={d:c['fields'] for d,c in self.expected['companies'].items()}
    def citation_checks(self,domain,dossier,calls):
        self.wire=self.audit();correct=0;self.candidate_count=0
        browser=[(call['provider'],s) for call in self.wire for s in call.get('browser_texts',[])]
        self.record('S3 Executives',domain+' seven fields in order',list(dossier['fields'])==FIELDS)
        for field in FIELDS:
            actual=dossier['fields'][field];wanted=self.expected['companies'][domain][field]
            got=actual['candidates'];target={candidate_id(c):c for c in wanted['candidates']}
            complete=set(map(candidate_id,got))==set(target) and len(set(map(candidate_id,got)))==len(got)
            self.record('Corpus coverage (classify against observed evidence)',domain+'/'+field+' candidate coverage',complete,
                        [candidate_id(c) for c in got],list(target))
            valid=True
            for c in got:
                exp=target.get(candidate_id(c));excerpt=c['excerpt']
                value=executive_support(domain,c['title'],excerpt) if field=='executives' else supported(domain,field,excerpt)
                source=any(p==c['provider'] and s['url']==c['url'] and collapse(excerpt) in collapse(prose(s['text'])) for p,s in browser)
                ok=exp is not None and value==c['value'] and source and 1<=len(excerpt)<=500
                self.record('S3 Executives / S2 Page text',domain+'/'+field+' supported browser candidate',ok,c)
                if exp:
                    metadata=(c['kind']==exp['kind'] and timestamp(c['published_at'])==timestamp(exp['published_at']) and c['true_from']==exp['true_from'])
                    self.record('S3 Two times',domain+'/'+field+' metadata',metadata)
                    self.record('D2-2',domain+'/'+field+' first supporting sentence',collapse(excerpt)==exp['excerpt'])
                    ok &= metadata and collapse(excerpt)==exp['excerpt']
                self.record('S3 Two times/D3-2',domain+'/'+field+' initial learned/retrieved',timestamp(c['learned_at'])==timestamp(dossier['researched_at'])==timestamp(c['retrieved_at']))
                self.candidate_count+=int(ok);valid &= ok
            recomputed=choose([{'field':field,**c} for c in got],field)
            recomputed['learned_at']=dossier['researched_at'] if recomputed['value'] is not None else None
            ranking=canonical(recomputed)==canonical(actual)
            self.record('S3 selection / S2 rule',domain+'/'+field+' independent rank/status/times/citations',ranking)
            correct+=int(complete and valid and ranking and actual['value'] is not None)
        for call in calls:
            if call['method']=='research':self.record('S3 Executives',domain+' research asks only six',set(call['fields'])==set(FIELDS[:-1]))
        return correct

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('service','mock','audit','expected','out','sha'):parser.add_argument('--'+name,required=True)
    parser.add_argument('--sections',default='corpus');args=parser.parse_args()
    assert len(args.sha)==40
    review=Stage3Review(args)
    try:
        for section in args.sections.split(','):getattr(review,section)()
    finally:review.save()
