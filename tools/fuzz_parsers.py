"""Fuzz the AEGIS discovery parsers, the most exposed code (they read attacker-influenced files).

Targets: certs.scan_file, configs.detect_and_parse, inventory.parse_manifest, certs.describe_certificate (via
scan_file on random DER/PEM-ish bytes). A finding is any uncaught exception that is NOT in the allow-list of
exceptions a parser may legitimately raise on bad input. Parsers must fail closed: refuse the file, never crash
the scan and never hang.

Runs under Google Atheris (coverage-guided) when it is installed, otherwise a plain pseudo-random fuzzer so it
works anywhere, including CI without Atheris. Usage:
    python tools/fuzz_parsers.py [iterations] [seed]      # random mode (default 20000 iters)
    python tools/fuzz_parsers.py --atheris -- <atheris args>
"""
import os
import random
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "SOURCE")]

from aegis.discovery import certs, configs, inventory  # noqa: E402

# Exceptions a parser is allowed to raise on malformed input (caught and reported as "refused", not a crash).
ALLOWED = (ValueError, OSError, UnicodeDecodeError, KeyError, IndexError)

SEEDS = [
    b"-----BEGIN CERTIFICATE-----\n", b"-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----\n",
    b"-----BEGIN PRIVATE KEY-----\nQQ==\n-----END PRIVATE KEY-----\n",
    b"-----BEGIN RSA PRIVATE KEY-----\nProc-Type: 4,ENCRYPTED\n",
    b"server { ssl_protocols TLSv1 TLSv1.2; ssl_certificate /x; }",
    b"<VirtualHost *:443>\nSSLProtocol all -SSLv3\nSSLCipherSuite HIGH\n</VirtualHost>",
    b"Protocol 2\nKexAlgorithms diffie-hellman-group1-sha1\nCiphers aes128-cbc",
    b"[system_default_sect]\nMinProtocol = TLSv1\nCipherString = DEFAULT",
    b'{"dependencies": {"left-pad": "1.0.0"}}', b"cryptography==3.0\npyOpenSSL<20",
    b"frontend f\n bind :443 ssl crt /x\n", b"module(load=\"x\")", b"\x30\x82\x01\x00", b"",
]
CONFIG_NAMES = ["nginx.conf", "httpd.conf", "sshd_config", "openssl.cnf", "haproxy.cfg", "site.conf"]
MANIFEST_NAMES = ["requirements.txt", "package.json", "pyproject.toml", "pom.xml", "go.mod", "Cargo.toml", "x.csproj"]


def _mutate(rng, data):
    if not data or rng.random() < 0.2:
        return bytes(rng.getrandbits(8) for _ in range(rng.randint(0, 400)))
    b = bytearray(data)
    for _ in range(rng.randint(1, 1 + len(b) // 8)):
        op = rng.randint(0, 3)
        if op == 0 and b:
            b[rng.randrange(len(b))] = rng.getrandbits(8)
        elif op == 1:
            b.insert(rng.randrange(len(b) + 1), rng.getrandbits(8))
        elif op == 2 and b:
            del b[rng.randrange(len(b))]
        else:
            b[rng.randrange(len(b) + 1):rng.randrange(len(b) + 1)] = rng.randbytes(rng.randint(0, 16))
    return bytes(b)


def _targets(rng, data, d):
    base = os.path.join(d, rng.choice(["x.pem", "x.crt", "x.key", "x.der", "x.p12"]))
    with open(base, "wb") as fh:
        fh.write(data)
    yield "certs.scan_file", lambda: certs.scan_file(base)
    cfg = os.path.join(d, rng.choice(CONFIG_NAMES))
    with open(cfg, "wb") as fh:
        fh.write(data)
    yield "configs.detect_and_parse", lambda: configs.detect_and_parse(cfg)
    man = os.path.join(d, rng.choice(MANIFEST_NAMES))
    with open(man, "wb") as fh:
        fh.write(data)
    yield "inventory.parse_manifest", lambda: inventory.parse_manifest(man)


def run_one(rng, d):
    data = _mutate(rng, rng.choice(SEEDS))
    crashes = []
    for name, call in _targets(rng, data, d):
        try:
            call()
        except ALLOWED:
            pass
        except RecursionError:
            crashes.append((name, "RecursionError", data))
        except Exception:
            crashes.append((name, traceback.format_exc(), data))
    return crashes


def random_mode(iters, seed):
    rng = random.Random(seed)
    crashes = []
    with tempfile.TemporaryDirectory() as d:
        for i in range(iters):
            crashes += run_one(rng, d)
            if (i + 1) % 5000 == 0:
                print(f"  {i + 1}/{iters} iterations, {len(crashes)} crashes", flush=True)
    if crashes:
        print(f"\nFAIL: {len(crashes)} unexpected crash(es):")
        for name, tb, data in crashes[:10]:
            print(f"\n--- {name} on {data[:60]!r} ---\n{tb}")
        return 1
    print(f"OK: {iters} iterations, 0 unexpected crashes (parsers failed closed on every input).")
    return 0


def atheris_mode(argv):
    import atheris
    with tempfile.TemporaryDirectory() as d:
        def one(raw):
            fdp = atheris.FuzzedDataProvider(raw)
            data = fdp.ConsumeBytes(fdp.remaining_bytes())
            p = os.path.join(d, "f.pem")
            open(p, "wb").write(data)
            for call in (lambda: certs.scan_file(p), lambda: configs.detect_and_parse(p),
                         lambda: inventory.parse_manifest(p)):
                try:
                    call()
                except ALLOWED:
                    pass
        atheris.Setup([sys.argv[0]] + argv, one)
        atheris.Fuzz()


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--atheris":
        atheris_mode(args[1:] and args[1:][args[1:].index("--") + 1:] if "--" in args[1:] else [])
    else:
        iters = int(args[0]) if args else 20000
        seed = int(args[1]) if len(args) > 1 else 0
        sys.exit(random_mode(iters, seed))
