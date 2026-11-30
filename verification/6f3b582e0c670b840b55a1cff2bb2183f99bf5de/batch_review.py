"""Prepared bounded HTTP batch controls. Not executed before an integrated SHA.

Destructive to the supplied throwaway service/mock. Requires sample mock and no
unrelated work. Exports/tokens never written; saved artifacts are public batches,
dossiers, assertion rows and aggregate mock charges. No product imports.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import time
from http_base import Review

class BatchReview(Review):
    def save(self):
        Path(self.args.out).write_text(json.dumps(dict(candidate_sha=self.args.sha,checks=self.rows,artifacts=self.artifacts),indent=2)+'\n')

    def same(self,label,actual,expected,clause='S4 Batches'):
        self.record(clause,label,actual==expected,actual,expected)

    def digest(self):
        state=self.request('GET','/_test/export',token=False)[1]
        return hashlib.sha256(json.dumps(state,sort_keys=True,separators=(',',':')).encode()).hexdigest()

    def terminal_batch(self,batch_id):
        deadline=time.monotonic()+30
        last=None
        while time.monotonic()<deadline:
            status,last,_=self.request('GET','/batches/'+batch_id)
            assert status==200,(status,last)
            self.record('S4 batch budget','observed batch never exceeds cap',0<=last['spent_units']<=last['budget_units'],
                        {'spent':last['spent_units'],'budget':last['budget_units']})
            if last['state']=='done':
                return last
            time.sleep(.05)
        raise TimeoutError('Batch remained running under30s external watchdog')

    def validation(self):
        self.reset()
        before=self.digest()
        good={'domains':['batch-one.test'],'budget_units':1}
        cases=[('missing domains',{'budget_units':1}),('empty domains',{'domains':[],'budget_units':1}),
               ('51 domains',{'domains':[f'limit-{i}.test' for i in range(51)],'budget_units':1}),
               ('duplicate normalized',{'domains':[' www.Acme.TEST. ','acme.test'],'budget_units':1}),
               ('bad domain',{'domains':['https://acme.test'],'budget_units':1}),
               ('missing budget',{'domains':['batch-one.test']})]
        cases += [(f'bad budget {i}',{**good,'budget_units':v}) for i,v in enumerate([None,'1',True,False,1.0,1.5,[],{},0,100001,-1])]
        for label,body in cases:
            self.expect('POST','/batches',422,body,key='invalid-'+label,code='validation_failed')
            self.same(label+' atomic',self.digest(),before,'§10/§7 no failed mutation')
        self.expect('POST','/batches',401,good,token=False,code='unauthenticated')
        self.expect('POST','/batches',400,good,code='missing_idempotency_key')
        self.expect('POST','/batches',422,good,key='k'*256,code='validation_failed')
        self.same('all rejected work no calls',len(self.calls()),0)
        self.save()

    def limits(self):
        for budget in (1,2,3,24,25,26,79,80,81,100000):
            self.reset()
            domains=[f'batch-{i}.test' for i in range(3)]
            began=time.monotonic()
            initial=self.expect('POST','/batches',202,{'domains':domains,'budget_units':budget},key='boundary')
            batch=self.terminal_batch(initial['batch_id'])
            elapsed=time.monotonic()-began
            dossiers=[self.expect('GET','/dossiers/'+d,200) for d in domains]
            calls=self.calls()
            external=sum(c['cost'] for c in calls)
            self.same(f'budget{budget} order',[d['domain'] for d in batch['dossiers']],domains)
            self.same(f'budget{budget} batch external',batch['spent_units'],external)
            self.same(f'budget{budget} dossier aggregate',sum(d['spent_units'] for d in dossiers),external)
            self.record('§8/9',f'budget{budget} all terminal<=10s and perbuild<=80',
                        elapsed<=10 and all(d['state']!='building' and d['spent_units']<=80 for d in dossiers),elapsed)
            # No particular allocation order is prescribed across concurrent builds.
            self.record('D4-3',f'budget{budget} aggregate cap',external<=budget,external,budget)
            self.artifacts[f'budget{budget}']=dict(batch=batch,dossiers=dossiers,external_units=external,elapsed=elapsed)
            self.save()

    def replay_owner_existing(self):
        self.reset()
        body={'domains':[' WWW.Batch-One.TEST. ','batch-two.test'],'budget_units':80}
        with ThreadPoolExecutor(max_workers=20) as pool:
            results=list(pool.map(lambda _:self.request('POST','/batches',body,key='same-key'),range(20)))
        self.same('one original202',sum(s==202 for s,_,_ in results),1,'§7')
        self.same('nineteen replays200',sum(s==200 for s,_,_ in results),19,'§7')
        original=next(b for s,b,_ in results if s==202)
        self.record('§7','all identical original bodies',all(b==original for _,b,_ in results))
        batch=self.terminal_batch(original['batch_id'])
        calls=len(self.calls())
        replay=self.expect('POST','/batches',200,{**body,'ignored':'anything'},key='same-key')
        self.same('completed replay original',replay,original,'§7')
        self.expect('POST','/batches',409,{**body,'budget_units':False},key='same-key',code='idempotency_key_reuse')
        bob=self.expect('POST','/auth/login',200,{'email':'bob@example.com','password':'correct horse'},token=False)
        self.expect('GET','/batches/'+batch['batch_id'],404,token=bob['token'],code='not_found')
        self.expect('GET','/batches/not-a-batch',404,code='not_found')
        for domain in ('batch-one.test','batch-two.test'):
            self.expect('GET','/dossiers/'+domain,200,token=bob['token'])
        self.same('reads/replay no calls',len(self.calls()),calls)
        existing=self.expect('POST','/batches',202,{'domains':['batch-two.test','batch-one.test'],'budget_units':1},key='existing-only')
        existing=self.terminal_batch(existing['batch_id'])
        self.same('existing batch zero',existing['spent_units'],0)
        self.same('existing order',[d['domain'] for d in existing['dossiers']],['batch-two.test','batch-one.test'])
        self.same('existing batch no calls',len(self.calls()),calls)
        self.artifacts['replay']=dict(original=original,completed=batch,existing=existing)
        self.save()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('service','mock','expected','out','sha'):
        parser.add_argument('--'+name,required=True)
    parser.add_argument('--sections',default='validation,limits,replay_owner_existing')
    args=parser.parse_args()
    assert len(args.sha)==40 and all(c in '0123456789abcdef' for c in args.sha)
    review=BatchReview(args)
    try:
        for section in args.sections.split(','):
            getattr(review,section)()
    finally:
        review.save()
    assert all(r['ok'] for r in review.rows)
