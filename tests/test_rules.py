from fit_mcp.core import weigh
def v(*E): return weigh(dict(evidence=[dict(n=i,key=str(i),claim=None,group=g,stance=s,strength=k) for i,(g,s,k) in enumerate(E)]))['verdict']
A,D='supports','contradicts'
def test_rules():
    assert v()=='Not enough to tell'
    assert v(('time',D,'hard'),('place',A,'strong'))=='Impossible'
    assert v(('source',D,'strong'))=="Doesn't add up"
    assert v(('time',D,'weak'))=='Not enough to tell'
    assert v(('time',D,'weak'),('time',D,'weak'))=='Not enough to tell'
    assert v(('time',D,'weak'),('look',D,'weak'))=="Doesn't add up"
    assert v(('time',A,'strong'),('place',A,'weak'))=='No conflict found'
    assert v(('time',A,'weak'),('place',A,'weak'))=='Not enough to tell'
    assert v(('time',A,'strong'),('time',A,'weak'))=='Not enough to tell'
    assert v(('time',A,'strong'),('place',A,'strong'),('look',D,'weak'))=='Not enough to tell'
