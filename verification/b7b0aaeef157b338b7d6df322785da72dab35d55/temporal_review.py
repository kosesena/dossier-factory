"""Bounded real HTTP sequence against the frozen temporal-corpus mock.

No product imports. Saves assertions/dossier evidence, never tokens or exports.
Requires a disposable candidate service and local mock; does not start either.
"""
import argparse
import json
from pathlib import Path
import time
from urllib.parse import urlencode

from http_base import Review
from selection_oracle import timestamp


def canonical(value):
    if isinstance(value,str) and timestamp(value):
        return timestamp(value).isoformat()
    if isinstance(value, dict):
        return {k: (timestamp(v).isoformat() if k in ('learned_at','retrieved_at','researched_at','published_at','as_of') and v is not None and timestamp(v) else canonical(v))
                for k, v in value.items()}
    if isinstance(value, list):
        return [canonical(v) for v in value]
    return value


class TemporalReview(Review):
    def same(self, label, actual, expected, clause='S3 temporal rules'):
        self.record(clause, label, canonical(actual) == canonical(expected), actual, expected)

    def run(self):
        self.reset()
        domain = self.expected['domain']
        sequence = self.expected['sequence']
        costs, original = [], None
        for index, step in enumerate(sequence):
            self.expect('POST','/_mock/epoch',204,{'epoch':step['epoch']},admin=True,token=False)
            self.expect('POST','/_test/clock',204,{'now':step['time']},token=False)
            prior_calls = len(self.calls())
            began = time.monotonic()
            if index == 0:
                original = self.expect('POST','/dossiers',202,{'domain':domain},key='s3-temporal-create')
            else:
                self.expect('POST',f'/dossiers/{domain}/refresh',202,key=f's3-temporal-{index}')
            dossier = self.terminal(domain,timeout=30)
            wall = time.monotonic()-began
            self.record('§8/G2',f'epoch{index} nofault <=10 seconds',wall<=10,wall)
            calls = self.calls()[prior_calls:]
            units = sum(c['cost'] for c in calls)
            costs.append(units)
            self.record('§9',f'epoch{index} external <=80',units<=80,units)
            self.same(f'epoch{index} aggregate spend',dossier['spent_units'],sum(costs),'§8/9')
            self.same(f'epoch{index} all seven fields',dossier['fields'],step['fields'])
            self.same(f'epoch{index} build request time',dossier['researched_at'],step['time'])
            history = self.expect('GET',f'/dossiers/{domain}/history',200)
            self.same(f'epoch{index} history',history,{'domain':domain,'fields':step['history']})
            feed = self.expect('GET','/changes?limit=200',200)
            self.same(f'epoch{index} feed',feed,{'changes':step['feed'],'has_more':False})
            for day, fields in step['values'].items():
                response=self.expect('GET',f'/dossiers/{domain}/values?'+urlencode({'true_at':day,'as_of':step['time']}),200)
                self.same(f'epoch{index} true_at {day}',response['fields'],fields)
            # Each prior timestamp can admit a later build at exactly the same instant.
            for prior in sequence[:index+1]:
                eligible=[j for j,s in enumerate(sequence[:index+1]) if timestamp(s['time'])<=timestamp(prior['time'])]
                last=sequence[max(eligible)]
                snapshot=self.expect('GET',f'/dossiers/{domain}?'+urlencode({'as_of':prior['time']}),200)
                self.same(f'epoch{index} snapshot {prior["time"]} fields',snapshot['fields'],last['fields'])
                self.same(f'epoch{index} snapshot spend',snapshot['spent_units'],sum(costs[j] for j in eligible))
                self.same(f'epoch{index} snapshot ready',snapshot['state'],'ready')
            self.artifacts[f'epoch{index}']={'wall_seconds':wall,'external_units':units,'dossier':dossier,'calls':calls}
            self.save()
        self.expect('GET',f'/dossiers/{domain}?as_of=2026-02-28T00%3A00%3A00Z',404,code='not_found')
        for query in ('','true_at=2025-02-29','true_at=2025-1-01','true_at=2025-01-01&as_of=2026-03-01T09:00:00'):
            self.expect('GET',f'/dossiers/{domain}/values?'+query,422,code='validation_failed')
        for query in ('since=-1','since=1.0','since=%2B1','since=1e2','limit=0','limit=201'):
            self.expect('GET','/changes?'+query,422,code='validation_failed')
        feed=sequence[-1]['feed']
        for since,limit in ((0,1),(0,200),(1,1),(len(feed),1),(len(feed)+1,200)):
            after=[e for e in feed if e['seq']>since]
            response=self.expect('GET',f'/changes?since={since}&limit={limit}',200)
            self.same(f'feed pagination {since}/{limit}',response,{'changes':after[:limit],'has_more':len(after)>limit})
        before=len(self.calls())
        replay=self.expect('POST','/dossiers',200,{'domain':domain},key='s3-temporal-create')
        self.same('historical create replay original response',replay,original,'§7')
        self.same('replay no provider work',len(self.calls()),before,'§7')
        self.save()

    def save(self):
        Path(self.args.out).write_text(json.dumps({'candidate_sha':self.args.sha,'checks':self.rows,'artifacts':self.artifacts},indent=2,ensure_ascii=False)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for argument in ('service','mock','expected','out','sha'):
        parser.add_argument('--'+argument,required=True)
    args=parser.parse_args()
    assert len(args.sha)==40, 'Exact integrated SHA required'
    review=TemporalReview(args)
    try:
        review.run()
    finally:
        review.save()
    assert all(row['ok'] for row in review.rows)
