"""Report manifests and signatures.

A manifest lists every exported file with its SHA-256, the audit-chain head at export time, the tool
version and the counts it summarises. It is signed with an Ed25519 key kept in the AEGIS data directory
(generated on first use, file mode 0600 where the OS supports it).

What verification proves — and what it does not (this text is shown to the user verbatim):
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization

from .. import __version__
from ..core.db import sha256, canon
from ..core.paths import data_dir

LIMITS = ("A valid signature shows that these files are byte-identical to what this AEGIS installation exported, "
          "and that the manifest was signed by the holder of the installation's signing key. It does NOT show that "
          "the underlying observations were true, complete, or collected from the systems named: a collector can be "
          "misconfigured, a scope can be incomplete, and anyone with the signing key could sign a fabricated report. "
          "Trust in the content requires trust in the operator, the scope record and the collection method.")


def _key_paths():
    d = data_dir() / "keys"
    d.mkdir(exist_ok=True)
    return d / "report_signing_ed25519.pem", d / "report_signing_ed25519.pub"


def signing_key():
    priv_p, pub_p = _key_paths()
    if not priv_p.exists():
        k = Ed25519PrivateKey.generate()
        priv_p.write_bytes(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
        try:
            os.chmod(priv_p, 0o600)
        except OSError:
            pass
        pub_p.write_bytes(k.public_key().public_bytes(serialization.Encoding.PEM,
                                                      serialization.PublicFormat.SubjectPublicKeyInfo))
    return serialization.load_pem_private_key(priv_p.read_bytes(), None)


def public_key_pem():
    signing_key()
    return _key_paths()[1].read_text()


def file_sha256(path):
    h = __import__("hashlib").sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(store, files, out_path, summary):
    head, seq = store.audit_head()
    chain = store.verify_audit_chain()
    man = dict(tool=f"AEGIS {__version__}", created=datetime.now(timezone.utc).isoformat(timespec="seconds"),
               files=[dict(name=os.path.basename(p), sha256=file_sha256(p), bytes=os.path.getsize(p)) for p in files],
               audit_chain=dict(head=head, rows=seq, verified_at_export=chain["ok"]), summary=summary,
               limits=LIMITS)
    body = canon(man).encode()
    sig = signing_key().sign(body)
    signed = dict(manifest=man, signature_ed25519=sig.hex(), public_key_pem=public_key_pem())
    Path(out_path).write_text(json.dumps(signed, indent=1))
    return signed


def verify_manifest(manifest_path, trusted_pubkey_pem=None):
    """Check signature and file hashes. If no trusted key is given, the embedded key is used and the result
    says so (self-asserted key: proves consistency, not origin)."""
    signed = json.loads(Path(manifest_path).read_text())
    man = signed["manifest"]
    pem = trusted_pubkey_pem or signed["public_key_pem"]
    pub = serialization.load_pem_public_key(pem.encode())
    res = dict(signature_valid=False, key_source="trusted key supplied" if trusted_pubkey_pem else
               "key embedded in manifest (self-asserted: proves consistency, not who signed)", files=[], limits=LIMITS)
    try:
        assert isinstance(pub, Ed25519PublicKey)
        pub.verify(bytes.fromhex(signed["signature_ed25519"]), canon(man).encode())
        res["signature_valid"] = True
    except Exception as e:
        res["signature_error"] = e.__class__.__name__
    base = Path(manifest_path).parent
    ok = True
    for f in man["files"]:
        p = base / f["name"]
        if not p.exists():
            res["files"].append(dict(name=f["name"], status="missing"))
            ok = False
            continue
        h = file_sha256(p)
        st = "ok" if h == f["sha256"] else "MODIFIED"
        ok &= st == "ok"
        res["files"].append(dict(name=f["name"], status=st))
    res["files_intact"] = ok
    res["valid"] = ok and res["signature_valid"]
    res["audit_chain_head_at_export"] = man["audit_chain"]
    return res
