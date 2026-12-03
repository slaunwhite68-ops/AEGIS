"""Knowledge base: standards references and library facts used by rules and migration planning.

Each entry records where it came from and whether it was checked (V = checked against the primary/official
source on the date given; S = from a secondary source; U = not checked). Rules must cite these IDs, so a
reader can see exactly which statement a finding rests on. Update this file, not the rules, when guidance
changes. Checked on 2026-12-03 unless stated.
"""

STANDARDS = {
    "NIST-IR-8547": dict(
        title="NIST IR 8547 (final, Oct 2026): Transition to Post-Quantum Cryptography Standards",
        url="https://csrc.nist.gov/pubs/ir/8547/final", status="V",
        summary="Quantum-vulnerable public-key algorithms (RSA, ECDSA, EdDSA signatures; DH/ECDH/MQV and RSA key "
                "establishment) at >=112-bit classical strength: deprecated after 2030, disallowed after 2035, "
                "regardless of key size. Federal high-value assets: PQC key establishment by 31 Dec 2030, PQC "
                "signatures by 31 Dec 2031. Replacements: ML-KEM (FIPS 203, ML-KEM-768 default), ML-DSA (FIPS 204), "
                "SLH-DSA (FIPS 205), LMS/XMSS (SP 800-208, stateful). SHA-1 deprecated; disallowed in FIPS-validated "
                "modules after 2030. 112-bit symmetric standards disallowed in 2030."),
    "NCSC-PQC-TIMELINES": dict(
        title="UK NCSC: Timelines for migration to post-quantum cryptography (March 2025)",
        url="https://www.ncsc.gov.uk/guidance/pqc-migration-timelines", status="V",
        summary="By 2028: define migration goals, full discovery of the estate, initial plan. By 2031: early "
                "highest-priority migrations, refined roadmap. By 2035: complete migration of all systems, "
                "services and products."),
    "FIPS-203": dict(title="FIPS 203 ML-KEM", url="https://csrc.nist.gov/pubs/fips/203/final", status="S", summary=""),
    "FIPS-204": dict(title="FIPS 204 ML-DSA", url="https://csrc.nist.gov/pubs/fips/204/final", status="S", summary=""),
    "FIPS-205": dict(title="FIPS 205 SLH-DSA", url="https://csrc.nist.gov/pubs/fips/205/final", status="S", summary=""),
    "SP800-131A": dict(title="NIST SP 800-131A Rev. 2: Transitioning the use of cryptographic algorithms and key lengths",
                       url="https://csrc.nist.gov/pubs/sp/800/131/a/r2/final", status="S",
                       summary="Keys below 112-bit security (e.g. RSA < 2048) disallowed; SHA-1 disallowed for "
                               "digital signature generation."),
    "SP800-57": dict(title="NIST SP 800-57 Pt 1 Rev. 5: comparable security strengths", status="S",
                     url="https://doi.org/10.6028/NIST.SP.800-57pt1r5", summary="RSA-2048 ~ 112-bit; RSA-3072 ~ 128-bit."),
    "RFC8996": dict(title="RFC 8996: Deprecating TLS 1.0 and TLS 1.1", url="https://www.rfc-editor.org/rfc/rfc8996",
                    status="S", summary="TLS 1.0 and 1.1 MUST NOT be used."),
    "SP800-52R2": dict(title="NIST SP 800-52 Rev. 2: TLS guidelines", url="https://csrc.nist.gov/pubs/sp/800/52/r2/final",
                       status="U", summary="Servers shall support TLS 1.2 and should support TLS 1.3."),
    "RFC7465": dict(title="RFC 7465: Prohibiting RC4 cipher suites", url="https://www.rfc-editor.org/rfc/rfc7465",
                    status="S", summary=""),
    "CABF-BR": dict(title="CA/Browser Forum Baseline Requirements (validity limits for TLS certificates)",
                    url="https://cabforum.org/working-groups/server/baseline-requirements/", status="U",
                    summary="Public TLS certificate maximum validity is being reduced in stages; check current BR."),
    "OPENSSH-PQ": dict(title="OpenSSH post-quantum cryptography page", url="https://www.openssh.com/pq.html", status="V",
                       summary="sntrup761x25519-sha512 since 9.0 (default); mlkem768x25519-sha256 added in 9.9 and the "
                               "default in 10.0."),
    "OPENSSL-3.5": dict(title="OpenSSL 3.5 LTS release (8 Apr 2025)",
                        url="https://openssl-library.org/post/2025-04-08-openssl-35-final-release", status="V",
                        summary="Adds ML-KEM, ML-DSA, SLH-DSA; LTS supported until 8 Apr 2030. OpenSSL 3.0 security "
                                "fixes until 7 Sep 2026."),
    "JEP-496": dict(title="JEP 496: ML-KEM in JDK 24", url="https://openjdk.org/jeps/496", status="V", summary=""),
    "GO-1.24-MLKEM": dict(title="Go 1.24 crypto/mlkem; X25519MLKEM768 default in crypto/tls",
                          url="https://github.com/golang/go/issues/69985", status="S", summary=""),
}

# Library catalogue: minimum versions with native NIST PQC support (None = not known / not checked).
LIBRARIES = {
    "openssl": dict(pqc_from="3.5.0", ref="OPENSSL-3.5", eol={"1.0": "2019-12-31", "1.1": "2023-09-11",
                                                             "3.0": "2026-09-07"}),
    "openssh": dict(pqc_from="9.0", pqc_default_mlkem="10.0", ref="OPENSSH-PQ"),
    "java": dict(pqc_from="24", ref="JEP-496"),
    "go": dict(pqc_from="1.24", ref="GO-1.24-MLKEM"),
    "cryptography": dict(pqc_from=None, ref=None, note="Python 'cryptography': PQC availability depends on version/backend; not verified here"),
    "pyopenssl": dict(pqc_from=None, ref=None),
    "pycryptodome": dict(pqc_from=None, ref=None),
    "pycrypto": dict(pqc_from=None, ref=None, deprecated="unmaintained since 2013; known CVEs"),
    "bouncycastle": dict(pqc_from=None, ref=None, note="PQC providers exist; version threshold not verified here"),
    "liboqs": dict(pqc_from="0.1", ref=None, note="Open Quantum Safe research library"),
    "node-forge": dict(pqc_from=None, ref=None),
    "jsrsasign": dict(pqc_from=None, ref=None),
    "rsa": dict(pqc_from=None, ref=None, note="pure-Python RSA package"),
    "ecdsa": dict(pqc_from=None, ref=None, note="python-ecdsa: documented side-channel caveats"),
    "paramiko": dict(pqc_from=None, ref=None),
    "golang.org/x/crypto": dict(pqc_from=None, ref="GO-1.24-MLKEM"),
}

# package names (lower-case) that indicate cryptographic functionality, per ecosystem
CRYPTO_PACKAGES = {
    "pypi": {"cryptography", "pyopenssl", "pycryptodome", "pycryptodomex", "pycrypto", "rsa", "ecdsa", "pynacl",
             "paramiko", "liboqs-python", "oqs", "jwcrypto", "pyjwt", "python-jose", "m2crypto", "certifi"},
    "npm": {"node-forge", "jsrsasign", "crypto-js", "jose", "jsonwebtoken", "elliptic", "tweetnacl", "bcrypt",
            "openpgp", "@noble/curves", "@noble/post-quantum"},
    "maven": {"bcprov-jdk18on", "bcprov-jdk15on", "bcpkix-jdk18on", "nimbus-jose-jwt", "jjwt", "tink"},
    "go": {"golang.org/x/crypto", "github.com/cloudflare/circl", "github.com/open-quantum-safe/liboqs-go"},
    "cargo": {"ring", "rustls", "openssl", "rsa", "ed25519-dalek", "p256", "ml-kem", "pqcrypto", "aws-lc-rs"},
    "nuget": {"bouncycastle.cryptography", "portable.bouncycastle", "system.security.cryptography.pkcs"},
}


def version_tuple(v):
    out = []
    for part in str(v).replace("-", ".").split("."):
        num = "".join(ch for ch in part if ch.isdigit())
        if not num:
            break
        out.append(int(num))
    return tuple(out)


def at_least(v, minimum):
    if v is None or minimum is None:
        return None
    return version_tuple(v) >= version_tuple(minimum)
