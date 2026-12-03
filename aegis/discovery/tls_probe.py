"""Active TLS observation of explicitly authorised endpoints (one handshake per protocol version).

This is the only collector that touches the network. It runs only for host:port targets listed in the
authorisation scope, performs ordinary TLS handshakes (no exploit traffic, no credential use), records the
negotiated protocol, cipher and presented certificate, and closes the connection.
"""
import socket
import ssl

from cryptography import x509

from .certs import describe_certificate

VERSIONS = [("TLSv1.0", ssl.TLSVersion.TLSv1), ("TLSv1.1", ssl.TLSVersion.TLSv1_1),
            ("TLSv1.2", ssl.TLSVersion.TLSv1_2), ("TLSv1.3", ssl.TLSVersion.TLSv1_3)]


def _handshake(host, port, version=None, timeout=5.0):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE          # we observe the presented chain; we do not trust it
    if version is not None:
        try:
            ctx.minimum_version = version
            ctx.maximum_version = version
        except ValueError:
            return dict(supported_by_client=False)
        try:
            ctx.set_ciphers("ALL:@SECLEVEL=0")
        except ssl.SSLError:
            pass
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as s:
            der = s.getpeercert(binary_form=True)
            return dict(protocol=s.version(), cipher=s.cipher(), cert_der=der)


def probe(host, port=443, timeout=5.0):
    obs = dict(kind="tls_endpoint", host=host, port=port, accepted=[], rejected=[], errors=[])
    try:
        r = _handshake(host, port, None, timeout)
        obs["default_protocol"] = r["protocol"]
        obs["default_cipher"] = r["cipher"][0] if r.get("cipher") else None
        if r.get("cert_der"):
            obs["certificate"] = describe_certificate(x509.load_der_x509_certificate(r["cert_der"]), f"tls://{host}:{port}")
    except Exception as e:
        obs["errors"].append(f"default handshake: {e.__class__.__name__}: {e}")
        return obs
    for name, v in VERSIONS:
        try:
            r = _handshake(host, port, v, timeout)
            if r.get("supported_by_client") is False:
                obs.setdefault("untestable", []).append(name)
            else:
                obs["accepted"].append(name)
        except (ssl.SSLError, ConnectionError, socket.timeout, OSError):
            obs["rejected"].append(name)
    obs["note"] = ("A protocol listed as 'untestable' could not be offered by this client's TLS library; absence "
                   "from 'accepted' is then not evidence that the server rejects it.")
    return obs
