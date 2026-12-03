"""RSA-style balanced test keys from the OS CSPRNG (secrets). challenge() returns ONLY N;
the factors are discarded inside the function and never reach the attacker.
Each prime: exactly h bits, top two bits set (so N has exactly 2h bits), BPSW-prime.
|p-q| > 2^(h - max(4, ceil(100h/1024))) : proportional analogue of FIPS 186 |p-q| > 2^(nlen/2-100)."""
import secrets, math, json, argparse
from .primality import is_probable_prime
def random_prime(h):
    while True:
        n=secrets.randbits(h)|(1<<(h-1))|(1<<(h-2))|1
        if is_probable_prime(n): return n
def min_gap_exp(h): return h-max(4, math.ceil(100*h/1024))
def generate_balanced(bits):
    if bits%2 or bits<32: raise ValueError("bits must be even and >=32")
    h=bits//2; g=1<<min_gap_exp(h)
    while True:
        p=random_prime(h); q=random_prime(h)
        if p!=q and abs(p-q)>g:
            N=p*q
            assert N.bit_length()==bits
            return N,p,q
def challenge(bits):
    """Return ONLY the modulus; factors are dropped here."""
    N,p,q=generate_balanced(bits); del p,q
    return N
if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--bits",type=int,required=True)
    ap.add_argument("--count",type=int,default=1); ap.add_argument("--out",required=True)
    a=ap.parse_args()
    json.dump({"bits":a.bits,"moduli":[str(challenge(a.bits)) for _ in range(a.count)]},open(a.out,"w"),indent=1)
