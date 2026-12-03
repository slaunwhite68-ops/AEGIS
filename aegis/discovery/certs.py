"""Certificate and key-file discovery (read-only).

Private keys: a file is read only far enough to locate PEM armour labels. Blocks labelled *PRIVATE KEY are
never decoded, parsed, stored or hashed; only the label, the file path, the file size and the file
permission bits are recorded. Certificates are parsed with `cryptography` (public data only).
"""
import os
import re
import stat
import ssl
import sys
import hashlib
from datetime import timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa, ec, dsa, ed25519, ed448, dh

PEM_RE = re.compile(rb"-----BEGIN ([A-Z0-9 ]+)-----(.*?)-----END \1-----", re.S)
CERT_EXT = {".pem", ".crt", ".cer", ".cert", ".der", ".ca-bundle"}
KEY_EXT = {".key", ".pem", ".p8"}
CONTAINER_EXT = {".p12", ".pfx", ".jks", ".keystore", ".bcfks"}
MAX_BYTES = 2 * 1024 * 1024


def describe_public_key(pk):
    if isinstance(pk, rsa.RSAPublicKey):
        return dict(algorithm="RSA", key_bits=pk.key_size, detail=f"RSA-{pk.key_size}", e=pk.public_numbers().e)
    if isinstance(pk, ec.EllipticCurvePublicKey):
        return dict(algorithm="ECDSA", key_bits=pk.curve.key_size, detail=f"EC-{pk.curve.name}", curve=pk.curve.name)
    if isinstance(pk, ed25519.Ed25519PublicKey):
        return dict(algorithm="EdDSA", key_bits=256, detail="Ed25519")
    if isinstance(pk, ed448.Ed448PublicKey):
        return dict(algorithm="EdDSA", key_bits=456, detail="Ed448")
    if isinstance(pk, dsa.DSAPublicKey):
        return dict(algorithm="DSA", key_bits=pk.key_size, detail=f"DSA-{pk.key_size}")
    if isinstance(pk, dh.DHPublicKey):
        return dict(algorithm="DH", key_bits=pk.key_size, detail=f"DH-{pk.key_size}")
    name = type(pk).__name__
    return dict(algorithm=name, key_bits=None, detail=name)


def describe_certificate(cert, source):
    try:
        pk = describe_public_key(cert.public_key())
    except Exception as e:                       # unsupported (e.g. PQC OIDs on an older library)
        pk = dict(algorithm="unparsed", key_bits=None, detail=f"unsupported public key: {e.__class__.__name__}",
                  spki_oid=cert.public_key_algorithm_oid.dotted_string)
    try:
        sig_hash = cert.signature_hash_algorithm.name if cert.signature_hash_algorithm else None
    except Exception:
        sig_hash = "unsupported"
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)
    except Exception:
        san = []
    try:
        bc = cert.extensions.get_extension_for_class(x509.BasicConstraints).value
        is_ca = bool(bc.ca)
    except Exception:
        is_ca = False
    fp = cert.fingerprint(hashes.SHA256()).hex()
    nb = cert.not_valid_before_utc.astimezone(timezone.utc)
    na = cert.not_valid_after_utc.astimezone(timezone.utc)
    return dict(kind="certificate", source=source, subject=cert.subject.rfc4514_string(),
                issuer=cert.issuer.rfc4514_string(), serial=hex(cert.serial_number),
                not_before=nb.isoformat(), not_after=na.isoformat(),
                signature_algorithm=cert.signature_algorithm_oid._name,
                signature_oid=cert.signature_algorithm_oid.dotted_string, signature_hash=sig_hash,
                public_key=pk, san_dns=san[:50], is_ca=is_ca, self_signed=cert.issuer == cert.subject,
                sha256_fingerprint=fp, validity_days=(na - nb).days)


def _perm_info(path):
    if sys.platform.startswith("win"):
        return dict(mode=None, group_or_world_readable=None, note="Windows ACLs not evaluated")
    st = os.stat(path)
    return dict(mode=oct(stat.S_IMODE(st.st_mode)), group_or_world_readable=bool(st.st_mode & (stat.S_IRGRP | stat.S_IROTH)),
                owner_uid=st.st_uid)


def scan_file(path):
    """Return (certs, keyfiles, containers) observed in one file."""
    certs, keys, containers = [], [], []
    ext = os.path.splitext(path)[1].lower()
    try:
        size = os.path.getsize(path)
        if size > MAX_BYTES or size == 0:
            return certs, keys, containers
    except OSError:
        return certs, keys, containers
    if ext in CONTAINER_EXT:
        containers.append(dict(kind="key_container", source=path, format=ext.lstrip("."), size=size,
                               note="container not opened (may hold private keys; no password use by design)",
                               permissions=_perm_info(path)))
        return certs, keys, containers
    with open(path, "rb") as fh:
        data = fh.read()
    if b"-----BEGIN" in data:
        for m in PEM_RE.finditer(data):
            label = m.group(1).decode(errors="replace")
            if "PRIVATE KEY" in label:
                keys.append(dict(kind="private_key_file", source=path, pem_label=label,
                                 encrypted=label.startswith("ENCRYPTED") or b"Proc-Type: 4,ENCRYPTED" in m.group(2)[:200],
                                 key_type_hint={"RSA PRIVATE KEY": "RSA", "EC PRIVATE KEY": "EC",
                                                "DSA PRIVATE KEY": "DSA", "OPENSSH PRIVATE KEY": "OpenSSH"}.get(label, "unknown (PKCS#8, not decoded by design)"),
                                 size=size, permissions=_perm_info(path)))
                continue                           # private key bytes are dropped here, never parsed
            if label in ("CERTIFICATE", "TRUSTED CERTIFICATE"):
                try:
                    cert = x509.load_pem_x509_certificate(m.group(0).replace(b"TRUSTED CERTIFICATE", b"CERTIFICATE"))
                    certs.append(describe_certificate(cert, path))
                except Exception as e:
                    certs.append(dict(kind="certificate_unparsed", source=path, error=e.__class__.__name__))
    elif ext in (".der", ".cer", ".crt"):
        try:
            certs.append(describe_certificate(x509.load_der_x509_certificate(data), path))
        except Exception:
            pass
    del data
    return certs, keys, containers


def scan_paths(paths, max_files=20000, follow_symlinks=False):
    out_c, out_k, out_x, errors, n = [], [], [], [], 0
    interesting = CERT_EXT | KEY_EXT | CONTAINER_EXT | {".conf", ".cfg", ".yml", ".yaml", ".json"}
    for root in paths:
        if os.path.isfile(root):
            files = [root]
        else:
            files = []
            for dp, dn, fn in os.walk(root, followlinks=follow_symlinks):
                dn[:] = [d for d in dn if d not in (".git", "node_modules", "__pycache__", ".venv", "proc", "sys")]
                for f in fn:
                    if os.path.splitext(f)[1].lower() in interesting:
                        files.append(os.path.join(dp, f))
        for p in files:
            n += 1
            if n > max_files:
                errors.append(f"file limit {max_files} reached")
                break
            try:
                c, k, x = scan_file(p)
                out_c += c
                out_k += k
                out_x += x
            except PermissionError:
                errors.append(f"permission denied: {p}")
            except Exception as e:
                errors.append(f"{e.__class__.__name__}: {p}")
    return out_c, out_k, out_x, dict(files_examined=n, errors=errors[:200])


def scan_windows_stores(stores=("ROOT", "CA", "MY")):
    """Windows certificate stores via the standard library (read-only). No-op elsewhere."""
    if not hasattr(ssl, "enum_certificates"):
        return [], dict(note="not Windows: certificate stores not available")
    certs = []
    for s in stores:
        try:
            for der, enc, trust in ssl.enum_certificates(s):
                if enc == "x509_asn":
                    try:
                        certs.append(describe_certificate(x509.load_der_x509_certificate(der), f"winstore:{s}"))
                    except Exception:
                        pass
        except Exception as e:
            certs.append(dict(kind="store_error", source=f"winstore:{s}", error=str(e)))
    return certs, dict(stores=list(stores))


def default_cert_locations():
    if sys.platform.startswith("win"):
        return [os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"))]
    return [p for p in ("/etc/ssl", "/etc/pki", "/etc/nginx", "/etc/apache2", "/etc/httpd", "/etc/haproxy",
                        "/etc/ssh", "/usr/local/etc") if os.path.isdir(p)]


def issued_by(child, parent):
    """True if parent's key verifies child's signature (confirmed issuance)."""
    try:
        child.verify_directly_issued_by(parent)
        return True
    except Exception:
        return False


def load_cert(path):
    with open(path, "rb") as fh:
        data = fh.read()
    if b"-----BEGIN CERTIFICATE" in data:
        return x509.load_pem_x509_certificates(data)
    return [x509.load_der_x509_certificate(data)]
