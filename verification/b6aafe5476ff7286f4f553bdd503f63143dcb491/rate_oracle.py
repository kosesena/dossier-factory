"""Independent D2-8 accounting from test proxy timestamps, not product counters."""
import json

def identity(call):
    return (call['provider'],call['method'],call['path'],json.dumps(call.get('body'),sort_keys=True,separators=(',',':')))

def union_seconds(intervals):
    end=None;total=0
    for left,right in sorted(intervals):
        if right<=left:continue
        if end is None or left>end: total+=right-left
        elif right>end: total+=right-end
        end=max(end or right,right)
    return total

def retry_measurement(calls,wall_seconds):
    last={};intervals=[];gaps=[]
    for call in sorted(calls,key=lambda x:x['started']):
        key=identity(call);previous=last.get(key)
        if previous and previous['status']==429:
            gap=call['started']-previous['answered']
            try: required=max(1.0,float(previous.get('retry_after') or 0))
            except ValueError: raise ValueError('HTTP-date Retry-After needs explicit wall-clock conversion; no silent exemption')
            gaps.append({'identity':key,'gap_seconds':gap,'required_seconds':required,'valid':gap>=1.0})
            intervals.append((previous['answered'],min(call['started'],previous['answered']+required)))
        last[key]=call
    excluded=union_seconds(intervals)
    return {'raw_wall_seconds':wall_seconds,'excluded_union_seconds':excluded,
            'adjusted_seconds':max(0,wall_seconds-excluded),'gaps':gaps,
            'all_retry_gaps_valid':all(g['valid'] for g in gaps)}

if __name__=='__main__':
    assert union_seconds([(0,1),(0.5,1.5)])==1.5
    assert union_seconds([(0,1),(2,3)])==2
    assert union_seconds([(0,3),(1,2)])==3
    base={'provider':'nimble','method':'POST','path':'/nimble/v2/extract','body':{'url':'x'}}
    rows=[{**base,'started':0,'answered':.2,'status':429}, {**base,'started':2.2,'answered':2.4,'status':200}]
    measured=retry_measurement(rows,3)
    assert abs(measured['excluded_union_seconds']-1)<1e-8
    assert abs(measured['adjusted_seconds']-2)<1e-8
    rows[1]['started']=.7
    assert not retry_measurement(rows,3)['all_retry_gaps_valid']
    print('6 rate-accounting self-checks passed')
