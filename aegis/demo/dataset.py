"""Demonstration estate generator. Everything created here is synthetic and flagged is_demo=1 in the store;
the UI and every export label it as demonstration data.

The generator writes a small fictitious estate ("Example Ltd") to a directory: a CA hierarchy, server
certificates with deliberate weaknesses, private key files (synthetic keys, some with loose permissions),
TLS / SSH / OpenSSL configuration files and dependency manifests. AEGIS then discovers it with the same
collectors used on real systems, so the demo exercises the real code paths.
"""
import datetime as dt
import os
from pathlib import Path

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, ec
from cryptography.hazmat.primitives.serialization import pkcs12

NOW = dt.datetime.now(dt.timezone.utc)


def _name(cn, o="Example Ltd (DEMO)"):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn), x509.NameAttribute(NameOID.ORGANIZATION_NAME, o)])


def _cert(subject, issuer, pub, signer, days_from=-30, days=365, ca=False, sans=(), hash_alg=None):
    b = (x509.CertificateBuilder().subject_name(subject).issuer_name(issuer).public_key(pub)
         .serial_number(x509.random_serial_number())
         .not_valid_before(NOW + dt.timedelta(days=days_from)).not_valid_after(NOW + dt.timedelta(days=days_from + days))
         .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True))
    if sans:
        b = b.add_extension(x509.SubjectAlternativeName([x509.DNSName(s) for s in sans]), critical=False)
    try:
        return b.sign(signer, hash_alg or hashes.SHA256())
    except Exception:
        # recent `cryptography` releases refuse to create SHA-1 signatures; the demo then uses SHA-256
        # and the SHA-1 rule is exercised by the unit tests with a stored fixture instead.
        return b.sign(signer, hashes.SHA256())


def _w(path, data, mode=0o644):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode())
    try:
        os.chmod(path, mode)
    except OSError:
        pass


def _pem(c):
    return c.public_bytes(serialization.Encoding.PEM)


def _key_pem(k):
    return k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL,
                           serialization.NoEncryption())


def generate(root):
    root = Path(root)
    pki, etc, apps = root / "pki", root / "etc", root / "apps"
    ca_k = rsa.generate_private_key(public_exponent=65537, key_size=4096)
    ca = _cert(_name("Example Root CA (DEMO)"), _name("Example Root CA (DEMO)"), ca_k.public_key(), ca_k, -400, 3650, True)
    in_k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    inter = _cert(_name("Example Issuing CA (DEMO)"), ca.subject, in_k.public_key(), ca_k, -300, 2920, True)
    _w(pki / "ca" / "root.crt", _pem(ca))
    _w(pki / "ca" / "issuing.crt", _pem(inter))
    leaves = {
        "www":      dict(k=rsa.generate_private_key(public_exponent=65537, key_size=2048), days_from=-60, days=1095, sans=["www.example.test"]),
        "legacy":   dict(k=rsa.generate_private_key(public_exponent=65537, key_size=1024), days_from=-700, days=1825, sans=["legacy.example.test"]),  # nosec B505 - deliberately weak (RSA-1024) synthetic demo key so AEGIS can detect and report it
        "api":      dict(k=ec.generate_private_key(ec.SECP256R1()), days_from=-10, days=380, sans=["api.example.test"]),
        "vpn":      dict(k=rsa.generate_private_key(public_exponent=65537, key_size=3072), days_from=-355, days=365 + 12, sans=["vpn.example.test"]),
        "intranet": dict(k=rsa.generate_private_key(public_exponent=65537, key_size=2048), days_from=-400, days=380, sans=["intranet.example.test"]),
        "payments": dict(k=rsa.generate_private_key(public_exponent=65537, key_size=2048), days_from=-100, days=2190, sans=["pay.example.test"], sha1=True),
    }
    for name, L in leaves.items():
        c = _cert(_name(L["sans"][0]), inter.subject, L["k"].public_key(), in_k, L["days_from"], L["days"], False, L["sans"],
                  hashes.SHA1() if L.get("sha1") else None)  # nosec B303 - SHA-1 used on purpose to seed a detectable weak-signature finding in the demo estate
        _w(pki / "certs" / f"{name}.crt", _pem(c) + _pem(inter))
        _w(pki / "private" / f"{name}.key", _key_pem(L["k"]), 0o644 if name in ("legacy", "payments") else 0o600)
    p12 = pkcs12.serialize_key_and_certificates(b"api-bundle", leaves["api"]["k"], None, None,
                                                serialization.BestAvailableEncryption(b"demo-only"))
    _w(pki / "private" / "api-bundle.p12", p12, 0o600)
    _w(etc / "nginx" / "sites" / "www.conf", f"""
server {{
    listen 443 ssl;
    server_name www.example.test;
    ssl_certificate     {pki}/certs/www.crt;
    ssl_certificate_key {pki}/private/www.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
}}
server {{
    listen 443 ssl;
    server_name legacy.example.test;
    ssl_certificate     {pki}/certs/legacy.crt;
    ssl_certificate_key {pki}/private/legacy.key;
    ssl_protocols TLSv1 TLSv1.1 TLSv1.2;
    ssl_ciphers ALL:RC4:3DES;
}}
server {{
    listen 443 ssl;
    server_name pay.example.test;
    ssl_certificate     {pki}/certs/payments.crt;
    ssl_certificate_key {pki}/private/payments.key;
    ssl_protocols TLSv1.2;
    ssl_ciphers ECDHE+AESGCM;
}}
""")
    _w(etc / "apache2" / "sites" / "intranet.conf", f"""<VirtualHost *:443>
  ServerName intranet.example.test
  SSLEngine on
  SSLProtocol all -SSLv3
  SSLCipherSuite HIGH:MEDIUM:!aNULL
  SSLCertificateFile {pki}/certs/intranet.crt
  SSLCertificateKeyFile {pki}/private/intranet.key
</VirtualHost>
""")
    _w(etc / "haproxy" / "haproxy.cfg", f"""global
    ssl-default-bind-ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256
    ssl-default-bind-options ssl-min-ver TLSv1.2
frontend api
    bind :443 ssl crt {pki}/certs/api.crt ssl-min-ver TLSv1.2
""")
    _w(etc / "ssh" / "sshd_config", """# DEMO
Port 22
KexAlgorithms curve25519-sha256,diffie-hellman-group14-sha1,diffie-hellman-group1-sha1
Ciphers aes256-gcm@openssh.com,aes128-ctr,3des-cbc
MACs hmac-sha2-256,hmac-md5
HostKeyAlgorithms ssh-ed25519,ssh-rsa
HostKey /etc/ssh/ssh_host_rsa_key
""")
    _w(etc / "ssl" / "openssl.cnf", """[system_default_sect]
MinProtocol = TLSv1.2
CipherString = DEFAULT@SECLEVEL=2
Groups = X25519:P-256
""")
    _w(apps / "billing" / "requirements.txt", "flask==2.2.5\ncryptography==41.0.7\npycrypto==2.6.1\nrequests==2.31.0\n")
    _w(apps / "portal" / "package.json", '{"name": "customer-portal", "dependencies": {"express": "^4.18.2", '
                                         '"node-forge": "^1.3.1", "jsonwebtoken": "^9.0.0"}}')
    _w(apps / "gateway" / "go.mod", "module example.test/gateway\n\ngo 1.22\n\nrequire (\n\tgolang.org/x/crypto v0.17.0\n)\n")
    _w(apps / "ledger" / "pom.xml", "<project><artifactId>ledger</artifactId><dependencies><dependency><groupId>org.bouncycastle"
                                    "</groupId><artifactId>bcprov-jdk18on</artifactId><version>1.77</version></dependency>"
                                    "</dependencies></project>")
    return root


DEMO_LIBRARIES = [
    dict(kind="library", name="openssl", version="1.1.1w", banner="OpenSSL 1.1.1w  11 Sep 2023 (DEMO)",
         method="DEMO observation (synthetic)", location="/usr/lib/x86_64-linux-gnu/libcrypto.so.1.1 (DEMO)"),
    dict(kind="library", name="openssl", version="3.5.1", banner="OpenSSL 3.5.1 (DEMO)",
         method="DEMO observation (synthetic)", location="/opt/edge/lib/libcrypto.so.3 (DEMO)"),
    dict(kind="library", name="openssh", version="8.9", banner="OpenSSH_8.9p1 (DEMO)", method="DEMO observation (synthetic)",
         location="/usr/bin/ssh (DEMO)"),
]


def load_demo(store, root):
    from ..discovery.engine import run_discovery, ingest, evaluate
    generate(root)
    sid, summary = run_discovery(store, "demo-loader", "DEMONSTRATION DATA: synthetic estate generated by AEGIS; "
                                 "no real system was scanned.", paths=[str(root)], include_libraries=False, is_demo=True)
    ingest(store, sid, dict(libraries=DEMO_LIBRARIES, host_label="demo host (synthetic)"), is_demo=True)
    evaluate(store, sid, is_demo=True)
    store.set_meta("demo_loaded", str(root))
    return sid, summary


def clear_demo(store):
    with store.con:
        for t in ("assets", "evidence", "relationships", "findings", "scans"):
            store.con.execute(f"DELETE FROM {t} WHERE is_demo=1")  # nosec B608 - t iterates a hardcoded tuple of table names, not user input
        store.con.execute("DELETE FROM experiments WHERE is_demo=1")
    store.audit("demo.cleared", "demo", None, {})
    store.set_meta("demo_loaded", "")
