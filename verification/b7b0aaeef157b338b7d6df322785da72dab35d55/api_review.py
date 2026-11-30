"""Stage2 independent black-box API/candidate review; requires an exact integrated SHA.

Audit proxy is test infrastructure; sample correctness is derived before execution.
Use --sections corpus for initial comparison; inherited API/state sections remain available.
"""
import argparse
import json
from pathlib import Path
import urllib.request
import time
from http_base import Review, FIXTURE
from rate_oracle import retry_measurement
from selection_oracle import FIELDS, select, timestamp, value_key
from support_oracle import collapse, prose, supported

def candidate_id(c): return (value_key(c['value']),c['url'])

class Stage2Review(Review):
    def audit(self,reset=False):
        req=urllib.request.Request(self.args.audit+('/_audit/reset' if reset else '/_audit/log'),method='POST' if reset else 'GET')
        with urllib.request.urlopen(req,timeout=5) as response:
            return json.load(response).get('calls',[])

    def reset(self):
        login=super().reset();self.audit(reset=True)
        if self.expected.get('epoch',0):
            self.expect('POST','/_mock/epoch',204,{'epoch':self.expected['epoch']},admin=True,token=False)
        return login

    def citation_checks(self,domain,dossier,calls):
        self.wire=self.audit();correct=0;correct_candidates=0
        self.record('S2 Candidates',domain+' exactly six fields',set(dossier['fields'])==set(FIELDS))
        browser=[(c['provider'],s) for c in self.wire for s in c.get('browser_texts',[])]
        browser.extend((c['provider'],s) for c in calls if c['method']=='load' and c['status']<400 for s in c.get('served',[]))
        for field in FIELDS:
            actual=dossier['fields'][field];expected=self.expected['companies'][domain][field]
            candidates=actual.get('candidates',[]);wanted=expected['candidates']
            actual_ids=[candidate_id(c) for c in candidates];wanted_ids=[candidate_id(c) for c in wanted]
            complete=set(actual_ids)==set(wanted_ids) and len(actual_ids)==len(set(actual_ids))
            self.record('S2 Candidates/D2-2',domain+'/'+field+' complete unique candidates',complete,actual_ids,wanted_ids)
            target={candidate_id(c):c for c in wanted};all_valid=True
            for c in candidates:
                exp=target.get(candidate_id(c));excerpt=c['excerpt']
                valid=exp is not None and supported(domain,field,excerpt)==c['value'] and 1<=len(excerpt)<=500
                served=any(provider==c['provider'] and item['url']==c['url'] and collapse(excerpt) in collapse(prose(item['text'])) for provider,item in browser)
                self.record('S2 Page text/D2-1',domain+'/'+field+' browser-served supporting excerpt',valid and served,c)
                if exp:
                    first=collapse(excerpt)==exp['excerpt']
                    metadata_ok=c.get('kind')==exp['kind'] and timestamp(c.get('published_at'))==timestamp(exp['published_at'])
                    self.record('S2 Candidates/D2-2',domain+'/'+field+' first supporting sentence',first,excerpt,exp['excerpt'])
                    self.record('S2 Page kind',domain+'/'+field+' kind/publication',metadata_ok,{'kind':c.get('kind'),'published_at':c.get('published_at')})
                    valid &= first and metadata_ok
                self.record('S2 Candidates/D2-5',domain+'/'+field+' retrieved at build time',timestamp(c.get('retrieved_at'))==timestamp(dossier['researched_at']))
                all_valid &= bool(valid and served)
                correct_candidates+=int(bool(valid and served))
            recomputed=select(candidates)
            rank_correct=actual==recomputed
            self.record('S2 selection/Status',domain+'/'+field+' independent selected rank/status/citations',rank_correct)
            correct+=int(complete and all_valid and rank_correct and actual['value'] is not None)
        self.candidate_count=correct_candidates
        return correct

    def cost_checks(self,domain,dossier,calls):
        wire=getattr(self,'wire',self.audit());prices=[]
        for c in wire:
            if c['status']>=400 or c['method']!='POST':continue
            body=c.get('body') or {};path=c['path'];provider=c['provider'];cost=0
            if provider=='nimble':
                if path.endswith('/search'):cost=15 if body.get('full_content') else 5 if body.get('search_depth')=='standard' else 1
                elif path.endswith('/extract'):cost=3 if body.get('render') is True else 1
                elif path.endswith('/agents/runs'):cost=25
            elif provider=='tavily':
                if path.endswith('/search'):cost=16 if body.get('search_depth')=='advanced' else 8
                elif path.endswith('/extract'):cost=2*len(body.get('urls',[]))
            prices.append(cost)
        # Browser loads travel via CDP/HTTPS, so their external mock log is authoritative.
        browser_units=sum(c['cost'] for c in calls if c['provider'] in ('kernel','browserbase'))
        units=sum(prices)+browser_units
        self.record('S2 Web access/S1§9',domain+' wire-derived prices equal external log',units==sum(c['cost'] for c in calls),units,sum(c['cost'] for c in calls))
        self.record('S1§9',domain+' spend<=80',units<=80,units)
        self.record('S1§8–9',domain+' cumulative spent matches one-build external log',dossier['spent_units']==units,dossier['spent_units'],units)
        exact=[c for c in calls if c['method']=='search' and c['status']<400 and c['query']==domain]
        self.record('S1§4',domain+' exactly one successful domain search',len(exact)==1,len(exact))
        self.artifacts.setdefault('wire',{})[domain]=wire
        return units

    def corpus(self):
        totals=[]
        for domain in sorted(self.expected['companies']):
            self.reset();_,dossier,elapsed=self.build(domain);calls=self.calls()
            self.record('S1§8',domain+' ready',dossier['state']=='ready')
            self.record('S1§8',domain+' researched_at clock',timestamp(dossier['researched_at'])==timestamp(FIXTURE['now']))
            correct=self.citation_checks(domain,dossier,calls);units=self.cost_checks(domain,dossier,calls)
            wanted=self.expected['companies'][domain]
            totals.append({'domain':domain,'units':units,'correct_fields':correct,
                           'expected_fields':sum(f['value'] is not None for f in wanted.values()),
                           'correct_candidates':self.candidate_count,'expected_candidates':sum(len(f['candidates']) for f in wanted.values()),'elapsed_seconds':elapsed})
            self.artifacts[domain]={'dossier':dossier,'calls':calls};self.save()
        self.artifacts['comparison']={'metric':'local proxy: units per independently correct field','companies':totals,
                                     'total_units':sum(t['units'] for t in totals),'correct_fields':sum(t['correct_fields'] for t in totals),
                                     'correct_candidates':sum(t['correct_candidates'] for t in totals)}
        self.save()

    def rate_limits(self):
        domain=next(iter(self.expected['companies']))
        for label,mode in [('no-refusal','none'),('first-refusal','throttle'),('three-refusals','rate_limit')]:
            self.reset()
            self.expect('POST','/_mock/faults',204,{'provider':'nimble','methods':['search','extract','research'],'mode':mode},admin=True,token=False)
            start=time.monotonic()
            self.expect('POST','/dossiers',202,{'domain':domain},key='s2-rate-'+label)
            dossier=self.terminal(domain,timeout=60);wall=time.monotonic()-start
            calls=self.calls();correct=self.citation_checks(domain,dossier,calls);units=self.cost_checks(domain,dossier,calls)
            measured=retry_measurement(self.wire,wall)
            self.record('S2 Rate limits/D2-6',label+' retry gaps>=1s',measured['all_retry_gaps_valid'],measured['gaps'])
            prompt=all(c['answered']-c['started']<=1 for c in self.wire)
            self.record('S1§8/D2-8',label+' prompt-provider condition',prompt)
            if prompt:self.record('S1§8/D2-8',label+' wall less union-required-waits<=10s',measured['adjusted_seconds']<=10,measured)
            self.artifacts['rate-'+label]={'dossier':dossier,'calls':calls,'wire':self.wire,'timing':measured,'correct_fields':correct,'units':units};self.save()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('service','mock','audit','expected','out','sha'):parser.add_argument('--'+name,required=True)
    parser.add_argument('--sections',default='corpus');args=parser.parse_args()
    if len(args.sha)!=40 or any(c not in '0123456789abcdef' for c in args.sha):parser.error('Full integrated SHA required')
    review=Stage2Review(args)
    try:
        for name in args.sections.split(','):getattr(review,name)()
    finally:review.save()
    raise SystemExit(int(any(not r['ok'] for r in review.rows)))
