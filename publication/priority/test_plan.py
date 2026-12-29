from publication.branches.test_branches import example
from .policy import compare,digest
from .run import proofs

def dev():
    a,o,k,r=example()
    scope=digest(a[0]['c'])
    doc=r[1][2](scope)
    r[1]=(*r[1][:2],None)
    return a,o,k,r,doc

def test_reassessment():
    a,o,k,r,doc=dev()
    base,f,p=compare(a,o,k,r,lambda *_:doc)
    assert not proofs(base) and len(proofs(p[0]))==2 and f==p
    assert p[0]["flagged"] and not p[0]["clinical_use"]
