"""Independent verification of a claimed factorisation."""
from .primality import is_probable_prime, miller_rabin_random
def verify(N,p,q):
    if p is None or q is None: return dict(verified=False,product=False,bpsw=False,mr40=False)
    prod=(p*q==N); nontriv=1<p<N and 1<q<N
    bpsw=is_probable_prime(p) and is_probable_prime(q)
    mr=miller_rabin_random(p) and miller_rabin_random(q)
    return dict(verified=prod and nontriv and bpsw and mr, product=prod, bpsw=bpsw, mr40=mr)
