"""Read-only parsers for TLS / SSH / OpenSSL configuration files.

Each parser returns a list of 'config observations': the file, the directives found (verbatim values), and
references to certificate / key paths. Unknown syntax is reported, not guessed.
"""
import os
import re
import sys

NGINX_KEYS = ("ssl_protocols", "ssl_ciphers", "ssl_certificate", "ssl_certificate_key", "ssl_dhparam",
              "ssl_ecdh_curve", "server_name", "listen", "ssl_conf_command")
APACHE_KEYS = ("SSLProtocol", "SSLCipherSuite", "SSLCertificateFile", "SSLCertificateKeyFile", "ServerName",
               "SSLOpenSSLConfCmd", "SSLHonorCipherOrder")
SSHD_KEYS = ("Ciphers", "KexAlgorithms", "MACs", "HostKeyAlgorithms", "PubkeyAcceptedAlgorithms", "HostKey",
             "PubkeyAcceptedKeyTypes")
HAPROXY_KEYS = ("ssl-min-ver", "ssl-max-ver", "ciphers", "ciphersuites", "crt", "ssl-default-bind-ciphers",
                "ssl-default-bind-options", "ssl-default-bind-ciphersuites")
OPENSSL_KEYS = ("MinProtocol", "MaxProtocol", "CipherString", "Ciphersuites", "Groups", "SignatureAlgorithms")


def _strip_comments(text):
    return "\n".join(l.split("#", 1)[0] for l in text.splitlines())


def parse_nginx(path, text):
    blocks = []
    body = _strip_comments(text)
    # split into server blocks (simple brace matching)
    for m in re.finditer(r"server\s*\{", body):
        depth, i = 1, m.end()
        while i < len(body) and depth:
            depth += {"{": 1, "}": -1}.get(body[i], 0)
            i += 1
        blocks.append(body[m.end():i - 1])
    if not blocks:
        blocks = [body]
    out = []
    for bi, b in enumerate(blocks):
        d = {}
        for k in NGINX_KEYS:
            vals = re.findall(rf"(?m)^\s*{k}\s+([^;]+);", b)
            if vals:
                d[k] = [v.strip() for v in vals]
        if not any(k.startswith("ssl_") for k in d):
            continue
        out.append(dict(kind="tls_config", product="nginx", source=path, block=bi, directives=d,
                        protocols=_split_protocols(d.get("ssl_protocols", [""])[0]),
                        ciphers=d.get("ssl_ciphers", [""])[0].strip("'\""),
                        cert_refs=d.get("ssl_certificate", []), key_refs=d.get("ssl_certificate_key", []),
                        dhparam=d.get("ssl_dhparam", [None])[0],
                        names=(d.get("server_name", [""])[0].split() if d.get("server_name") else [])))
    return out


def parse_apache(path, text):
    body = _strip_comments(text)
    d = {}
    for k in APACHE_KEYS:
        vals = re.findall(rf"(?mi)^\s*{k}\s+(.+)$", body)
        if vals:
            d[k] = [v.strip() for v in vals]
    if not any(k.startswith("SSL") for k in d):
        return []
    return [dict(kind="tls_config", product="apache", source=path, block=0, directives=d,
                 protocols=_apache_protocols(d.get("SSLProtocol", [""])[0]),
                 ciphers=d.get("SSLCipherSuite", [""])[0], cert_refs=d.get("SSLCertificateFile", []),
                 key_refs=d.get("SSLCertificateKeyFile", []), dhparam=None,
                 names=d.get("ServerName", []))]


def parse_haproxy(path, text):
    body = _strip_comments(text)
    d = {}
    for k in HAPROXY_KEYS:
        vals = re.findall(rf"{re.escape(k)}\s+(\S+)", body)
        if vals:
            d[k] = vals
    if not d:
        return []
    prot = []
    if "ssl-min-ver" in d:
        order = ["SSLv3", "TLSv1.0", "TLSv1.1", "TLSv1.2", "TLSv1.3"]
        mv = d["ssl-min-ver"][0]
        prot = order[order.index(mv):] if mv in order else []
    return [dict(kind="tls_config", product="haproxy", source=path, block=0, directives=d, protocols=prot,
                 ciphers=(d.get("ciphers") or d.get("ssl-default-bind-ciphers") or [""])[0],
                 cert_refs=d.get("crt", []), key_refs=[], dhparam=None, names=[])]


def parse_sshd(path, text):
    body = _strip_comments(text)
    d = {}
    for k in SSHD_KEYS:
        vals = re.findall(rf"(?mi)^\s*{k}\s+(.+)$", body)
        if vals:
            d[k] = [v.strip() for v in vals]
    return [dict(kind="ssh_config", product="openssh", source=path, directives=d,
                 kex=d.get("KexAlgorithms", [""])[0].split(","), ciphers=d.get("Ciphers", [""])[0].split(","),
                 macs=d.get("MACs", [""])[0].split(","), hostkey_algs=d.get("HostKeyAlgorithms", [""])[0].split(","),
                 key_refs=d.get("HostKey", []), cert_refs=[], explicit=bool(d))]


def parse_openssl_cnf(path, text):
    body = _strip_comments(text)
    d = {}
    for k in OPENSSL_KEYS:
        vals = re.findall(rf"(?m)^\s*{k}\s*=\s*(.+)$", body)
        if vals:
            d[k] = [v.strip() for v in vals]
    if not d:
        return []
    order = ["SSLv3", "TLSv1", "TLSv1.1", "TLSv1.2", "TLSv1.3"]
    mp = d.get("MinProtocol", [None])[0]
    prot = [p.replace("TLSv1", "TLSv1.0") if p == "TLSv1" else p for p in order[order.index(mp):]] if mp in order else []
    return [dict(kind="tls_config", product="openssl.cnf", source=path, block=0, directives=d, protocols=prot,
                 ciphers=d.get("CipherString", [""])[0], cert_refs=[], key_refs=[], dhparam=None, names=[],
                 groups=d.get("Groups", [""])[0])]


def _split_protocols(s):
    return [p.replace("TLSv1 ", "TLSv1.0 ").strip() if p == "TLSv1" else p for p in s.split()] if s else []


def _apache_protocols(s):
    allp = ["SSLv3", "TLSv1.0", "TLSv1.1", "TLSv1.2", "TLSv1.3"]
    if not s:
        return []
    cur = set()
    for tok in s.split():
        sign = tok[0] if tok[0] in "+-" else "+"
        name = tok.lstrip("+-")
        names = allp if name.lower() == "all" else ["TLSv1.0" if name == "TLSv1" else name]
        cur = cur | set(names) if sign == "+" else cur - set(names)
    return [p for p in allp if p in cur]


def detect_and_parse(path):
    name = os.path.basename(path).lower()
    try:
        with open(path, "r", errors="replace") as fh:
            text = fh.read(1 << 20)
    except OSError:
        return []
    if "sshd_config" in name:
        return parse_sshd(path, text)
    if name in ("openssl.cnf", "openssl.conf") or "openssl" in name and name.endswith((".cnf", ".conf")):
        return parse_openssl_cnf(path, text)
    if "haproxy" in name:
        return parse_haproxy(path, text)
    if "ssl_protocols" in text or "ssl_certificate" in text:
        return parse_nginx(path, text)
    if re.search(r"(?mi)^\s*SSL(Protocol|CertificateFile|CipherSuite)", text):
        return parse_apache(path, text)
    return []


def scan_configs(paths, max_files=5000):
    out, n = [], 0
    for root in paths:
        files = [root] if os.path.isfile(root) else [os.path.join(dp, f) for dp, dn, fn in os.walk(root)
                                                    for f in fn if f.endswith((".conf", ".cnf", ".cfg")) or "sshd_config" in f or f in ("nginx.conf",)]
        for p in files:
            n += 1
            if n > max_files:
                break
            out += detect_and_parse(p)
    return out


def default_config_locations():
    if sys.platform.startswith("win"):
        return []
    return [p for p in ("/etc/nginx", "/etc/apache2", "/etc/httpd", "/etc/haproxy", "/etc/ssh/sshd_config",
                        "/etc/ssl/openssl.cnf", "/usr/lib/ssl/openssl.cnf") if os.path.exists(p)]
