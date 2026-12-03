"""Finding rules. Each rule inspects stored assets (never raw systems) and emits findings that cite a
standard from kb.STANDARDS. Wording is deliberately precise: a quantum-vulnerable algorithm is reported as
needing migration under published timelines, not as broken today.
"""
from datetime import datetime, timezone

from ..core.models import Severity, Confidence
from .kb import LIBRARIES, at_least

WEAK_CIPHER_TOKENS = ("RC4", "3DES", "DES-CBC3", "DES-CBC", "NULL", "EXPORT", "EXP-", "MD5", "aNULL", "eNULL", "IDEA", "SEED")
WEAK_SSH = {"diffie-hellman-group1-sha1": "high", "diffie-hellman-group14-sha1": "medium", "ssh-rsa": "medium",
            "ssh-dss": "high", "3des-cbc": "high", "arcfour": "high", "arcfour128": "high", "arcfour256": "high",
            "hmac-md5": "high", "hmac-sha1": "low", "aes128-cbc": "low", "aes256-cbc": "low"}
PQ_SSH_KEX = ("mlkem768x25519-sha256", "sntrup761x25519-sha512", "sntrup761x25519-sha512@openssh.com",
              "mlkem768nistp256-sha256", "mlkem1024nistp384-sha384")
QV = {"RSA", "ECDSA", "EdDSA", "DSA", "DH"}


def _now():
    return datetime.now(timezone.utc)


def _f(asset, rule, title, sev, obs, std, rem, method, conf=Confidence.CONFIRMED.value):
    return dict(asset_id=asset["id"], rule_id=rule, title=title, severity=sev, observation=obs, standards=std,
                remediation=rem, detection_method=method, confidence=conf,
                evidence_ids=asset["attributes"].get("evidence_ids", []))


def certificate_rules(asset):
    a = asset["attributes"]
    out = []
    pk = a.get("public_key", {})
    alg, bits = pk.get("algorithm"), pk.get("key_bits")
    method = "certificate parsed (X.509, public data only)"
    na = datetime.fromisoformat(a["not_after"]) if a.get("not_after") else None
    if alg == "RSA" and bits and bits < 2048:
        out.append(_f(asset, "AEG-KEY-001", f"RSA key below 2048 bits ({bits})", Severity.HIGH.value,
                      f"Public key RSA-{bits} (< 112-bit security).", ["SP800-131A", "SP800-57"],
                      "Reissue with ML-DSA where supported, otherwise RSA-3072+ / ECDSA P-256+ as an interim step.", method))
    if alg == "DSA":
        out.append(_f(asset, "AEG-KEY-002", "DSA public key", Severity.HIGH.value, f"DSA-{bits}", ["SP800-131A"],
                      "Replace DSA keys; DSA signature generation is no longer approved.", method))
    h = (a.get("signature_hash") or "").lower()
    if h in ("sha1", "md5", "md2") and not a.get("self_signed"):
        out.append(_f(asset, "AEG-SIG-001", f"Certificate signed with {h.upper()}", Severity.HIGH.value,
                      f"signatureAlgorithm={a.get('signature_algorithm')}", ["SP800-131A", "NIST-IR-8547"],
                      "Reissue the certificate with a SHA-256 (or stronger) signature.", method))
    elif h in ("sha1", "md5") and a.get("self_signed"):
        out.append(_f(asset, "AEG-SIG-002", f"Self-signed trust anchor uses {h.upper()} self-signature", Severity.INFO.value,
                      "The self-signature of a trust anchor is not normally relied on; recorded for inventory.",
                      ["SP800-131A"], "Plan replacement of legacy roots.", method))
    if na:
        days = (na - _now()).days
        if days < 0:
            out.append(_f(asset, "AEG-EXP-001", "Certificate expired", Severity.HIGH.value,
                          f"notAfter={a['not_after']} ({-days} days ago)", ["CABF-BR"], "Renew or remove the certificate.", method))
        elif days <= 30:
            out.append(_f(asset, "AEG-EXP-002", f"Certificate expires within 30 days ({days} d)", Severity.MEDIUM.value,
                          f"notAfter={a['not_after']}", ["CABF-BR"], "Renew before expiry.", method))
        elif days <= 90:
            out.append(_f(asset, "AEG-EXP-003", f"Certificate expires within 90 days ({days} d)", Severity.LOW.value,
                          f"notAfter={a['not_after']}", ["CABF-BR"], "Schedule renewal.", method))
    if alg in QV:
        long_lived = bool(na and na.year > 2030)
        out.append(_f(asset, "AEG-PQC-001", f"Quantum-vulnerable public key ({pk.get('detail')})",
                      Severity.MEDIUM.value if long_lived else Severity.LOW.value,
                      f"{pk.get('detail')}; NIST IR 8547: deprecated after 2030, disallowed after 2035. "
                      f"{'Validity extends beyond 2030.' if long_lived else 'Expires before 2031.'} "
                      "Not broken by any known classical method at this size; migration required by the published timelines.",
                      ["NIST-IR-8547", "NCSC-PQC-TIMELINES", "FIPS-204"],
                      "Inventory dependants (see Dependency Graph); plan ML-DSA (FIPS 204) or hybrid certificates once the "
                      "relying parties support them.", method))
    return out


def keyfile_rules(asset):
    a = asset["attributes"]
    out = []
    perm = a.get("permissions", {})
    if perm.get("group_or_world_readable"):
        out.append(_f(asset, "AEG-KEYF-001", "Private key file readable by group or others", Severity.HIGH.value,
                      f"mode={perm.get('mode')} (file contents were not read beyond the PEM label)", ["SP800-57"],
                      "Restrict permissions to the owning service account (e.g. chmod 600).", "file metadata (stat)"))
    if a.get("kind") == "private_key_file" and not a.get("encrypted"):
        out.append(_f(asset, "AEG-KEYF-002", "Unencrypted private key on disk", Severity.INFO.value,
                      f"PEM label '{a.get('pem_label')}' (not encrypted at rest)", ["SP800-57"],
                      "Consider an HSM / OS key store or encrypted key storage.", "PEM label only"))
    return out


def tls_config_rules(asset):
    a = asset["attributes"]
    out = []
    method = f"configuration parsed ({a.get('product')})"
    prot = a.get("protocols") or []
    for bad, sev in (("SSLv2", "critical"), ("SSLv3", "critical"), ("TLSv1.0", "high"), ("TLSv1.1", "high")):
        if bad in prot:
            out.append(_f(asset, f"AEG-TLS-{bad}", f"{bad} enabled", sev, f"protocols = {' '.join(prot)}",
                          ["RFC8996", "SP800-52R2"], "Disable; allow TLS 1.2 and TLS 1.3 only.", method))
    if prot and "TLSv1.3" not in prot:
        out.append(_f(asset, "AEG-TLS-013", "TLS 1.3 not enabled", Severity.LOW.value, f"protocols = {' '.join(prot)}",
                      ["SP800-52R2", "NIST-IR-8547"],
                      "Enable TLS 1.3; hybrid ML-KEM key exchange is only defined for TLS 1.3.", method))
    c = a.get("ciphers") or ""
    weak = [t for t in WEAK_CIPHER_TOKENS if t.lower() in c.lower() and f"!{t}".lower() not in c.lower()]
    if weak:
        out.append(_f(asset, "AEG-TLS-CIPH", "Weak cipher suites permitted", Severity.HIGH.value,
                      f"cipher string contains {', '.join(weak)}: {c[:160]}", ["RFC7465", "SP800-52R2"],
                      "Remove RC4/3DES/NULL/EXPORT/MD5 suites.", method))
    if a.get("dh_bits") and a["dh_bits"] < 2048:
        out.append(_f(asset, "AEG-TLS-DH", f"Finite-field DH parameters of {a['dh_bits']} bits", Severity.HIGH.value,
                      f"ssl_dhparam = {a.get('dhparam')}", ["SP800-131A"], "Use >= 2048-bit groups or ECDHE only.", method))
    groups = (a.get("groups") or "").lower()
    if prot and "mlkem" not in groups and "TLSv1.3" in prot:
        out.append(_f(asset, "AEG-PQC-TLS", "No hybrid post-quantum key exchange configured", Severity.INFO.value,
                      "No ML-KEM hybrid group configured explicitly; the effective default depends on the TLS library version.",
                      ["NIST-IR-8547", "NCSC-PQC-TIMELINES", "FIPS-203", "OPENSSL-3.5"],
                      "Once the library supports it (OpenSSL >= 3.5), enable X25519MLKEM768 to protect against "
                      "harvest-now-decrypt-later.", method, Confidence.INFERRED.value))
    return out


def ssh_rules(asset):
    a = asset["attributes"]
    out = []
    method = "sshd_config parsed"
    allalg = set(x.strip() for x in (a.get("kex") or []) + (a.get("ciphers") or []) + (a.get("macs") or [])
                 + (a.get("hostkey_algs") or []) if x.strip())
    for alg, sev in WEAK_SSH.items():
        if alg in allalg:
            out.append(_f(asset, f"AEG-SSH-{alg}", f"Weak SSH algorithm enabled: {alg}", sev, f"explicitly configured: {alg}",
                          ["SP800-131A"], f"Remove {alg} from sshd_config.", method))
    kex = [k.strip() for k in (a.get("kex") or []) if k.strip()]
    if kex and not any(k in PQ_SSH_KEX for k in kex):
        out.append(_f(asset, "AEG-PQC-SSH", "SSH key exchange list excludes post-quantum hybrids", Severity.MEDIUM.value,
                      f"KexAlgorithms = {','.join(kex)}", ["OPENSSH-PQ", "NIST-IR-8547"],
                      "Add mlkem768x25519-sha256 (OpenSSH >= 9.9) before classical KEX.", method))
    return out


def library_rules(asset):
    a = asset["attributes"]
    out = []
    name, ver = a.get("name"), a.get("version")
    info = LIBRARIES.get(name)
    method = a.get("method", "library detection")
    if not info or not ver:
        return out
    if info.get("deprecated"):
        out.append(_f(asset, "AEG-LIB-DEP", f"Deprecated cryptographic library: {name}", Severity.MEDIUM.value,
                      info["deprecated"], [], "Replace with a maintained library.", method))
    if name == "openssl":
        mm = ".".join(ver.split(".")[:2])
        eol = info["eol"].get(mm) or info["eol"].get(ver.split(".")[0] + "." + ver.split(".")[1] if "." in ver else ver)
        if eol and eol < _now().date().isoformat():
            out.append(_f(asset, "AEG-LIB-EOL", f"OpenSSL {ver} past end of security support ({eol})", Severity.HIGH.value,
                          f"{a.get('banner')}", ["OPENSSL-3.5"], "Upgrade to a supported release (3.5 LTS).", method))
    ok = at_least(ver, info.get("pqc_from"))
    if ok is False:
        out.append(_f(asset, "AEG-PQC-LIB", f"{name} {ver} lacks native NIST PQC algorithms (needs >= {info['pqc_from']})",
                      Severity.MEDIUM.value, f"version {ver} < {info['pqc_from']}", [info["ref"], "NCSC-PQC-TIMELINES"],
                      f"Upgrade {name}; this blocks PQC migration of everything that depends on it.", method))
    return out


def run_rules(asset):
    k = asset["kind"]
    if k == "certificate":
        return certificate_rules(asset)
    if k in ("private_key_file", "key_container"):
        return keyfile_rules(asset)
    if k == "tls_config":
        return tls_config_rules(asset)
    if k == "ssh_config":
        return ssh_rules(asset)
    if k == "library":
        return library_rules(asset)
    return []
