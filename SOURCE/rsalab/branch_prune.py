"""LSB-first (2-adic) reconstruction of p,q from N, optionally with randomly known bits
(side information, Heninger-Shacham style restricted to p,q). With no known bits every level
doubles the candidate set: 2^(i) valid pairs mod 2^(i+1) -> ~sqrt(N) work."""
def branch_and_prune(N,h,known_p=None,known_q=None,max_nodes=2*10**6):
    known_p=known_p or {}; known_q=known_q or {}
    cands=[(1,1)]; widths=[1]; nodes=1
    for i in range(1,h):
        mod=1<<(i+1); Ni=N%mod; new=[]
        ops=(known_p.get(i),known_q.get(i))
        for p,q in cands:
            for bp in ((ops[0],) if ops[0] is not None else (0,1)):
                for bq in ((ops[1],) if ops[1] is not None else (0,1)):
                    pp=p|(bp<<i); qq=q|(bq<<i)
                    if pp*qq%mod==Ni: new.append((pp,qq))
        cands=new; widths.append(len(cands)); nodes+=len(cands)
        if nodes>max_nodes: return dict(factor=None,status="budget",widths=widths,nodes=nodes)
    for p,q in cands:
        if p*q==N and p>1 and q>1: return dict(factor=(p,q),status="ok",widths=widths,nodes=nodes)
    return dict(factor=None,status="notfound",widths=widths,nodes=nodes)
def expected_branching(delta): return 2-2*delta+delta*delta/2
