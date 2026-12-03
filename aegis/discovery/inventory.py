"""Cryptographic library and dependency-manifest discovery (read-only)."""
import glob
import json
import os
import re
import shutil
import ssl
import subprocess
import sys

try:
    import tomllib
except ImportError:            # Python < 3.11
    tomllib = None

from ..analysis.kb import CRYPTO_PACKAGES


def detect_libraries():
    """Libraries visible to this host. Every item says how it was observed."""
    out = []
    out.append(dict(kind="library", name="openssl", version=ssl.OPENSSL_VERSION.split()[1] if ssl.OPENSSL_VERSION else None,
                    banner=ssl.OPENSSL_VERSION, method="python ssl.OPENSSL_VERSION (the OpenSSL linked into this Python)",
                    location=sys.executable))
    exe = shutil.which("openssl")
    if exe:
        try:
            r = subprocess.run([exe, "version"], capture_output=True, text=True, timeout=5)
            m = re.search(r"OpenSSL\s+(\S+)", r.stdout)
            out.append(dict(kind="library", name="openssl", version=m.group(1) if m else None, banner=r.stdout.strip(),
                            method="`openssl version` (read-only command)", location=exe))
        except Exception as e:
            out.append(dict(kind="library", name="openssl", version=None, banner=str(e), method="openssl version failed",
                            location=exe))
    ssh = shutil.which("ssh")
    if ssh:
        try:
            r = subprocess.run([ssh, "-V"], capture_output=True, text=True, timeout=5)
            txt = (r.stderr or r.stdout).strip()
            m = re.search(r"OpenSSH_([\d.p]+)", txt)
            out.append(dict(kind="library", name="openssh", version=m.group(1).split("p")[0] if m else None, banner=txt,
                            method="`ssh -V` (read-only command)", location=ssh))
        except Exception:
            pass
    java = shutil.which("java")
    if java:
        try:
            r = subprocess.run([java, "-version"], capture_output=True, text=True, timeout=10)
            txt = (r.stderr or r.stdout).strip().splitlines()[0]
            m = re.search(r'version "(\d+)', txt)
            out.append(dict(kind="library", name="java", version=m.group(1) if m else None, banner=txt,
                            method="`java -version`", location=java))
        except Exception:
            pass
    # shared objects / DLLs on disk (names only; files are not opened)
    pats = (["C:\\Windows\\System32\\libcrypto*.dll", "C:\\Program Files\\*\\libcrypto*.dll"] if sys.platform.startswith("win")
            else ["/usr/lib/*/libcrypto.so*", "/usr/lib64/libcrypto.so*", "/lib/*/libcrypto.so*", "/usr/local/lib/libcrypto.so*"])
    seen = set()
    for pat in pats:
        for p in glob.glob(pat):
            real = os.path.realpath(p)
            if real in seen:
                continue
            seen.add(real)
            m = re.search(r"libcrypto[.-]?(?:so\.)?([\d.]+)", os.path.basename(real))
            out.append(dict(kind="library", name="openssl", version=None,
                            soname_version=m.group(1) if m else None, method="shared-object file name (not opened)",
                            location=real))
    # Python packages in this interpreter
    try:
        from importlib import metadata
        for dist in metadata.distributions():
            n = (dist.metadata["Name"] or "").lower()
            if n in CRYPTO_PACKAGES["pypi"]:
                out.append(dict(kind="library", name=n, version=dist.version, method="importlib.metadata (this Python)",
                                location=str(dist.locate_file(""))))
    except Exception:
        pass
    return out


def _deps(eco, pairs, path):
    return [dict(ecosystem=eco, name=n.strip().lower(), version=(v or "").strip() or None, manifest=path,
                 crypto=n.strip().lower() in CRYPTO_PACKAGES.get(eco, set())) for n, v in pairs if n]


def parse_manifest(path):
    name = os.path.basename(path)
    try:
        with open(path, "r", errors="replace") as fh:
            text = fh.read(2 << 20)
    except OSError:
        return None
    deps, eco, project = [], None, None
    if name.startswith("requirements") and name.endswith(".txt"):
        eco = "pypi"
        pairs = []
        for line in text.splitlines():
            line = line.split("#", 1)[0].strip()
            m = re.match(r"([A-Za-z0-9_.\-]+)\s*(?:\[.*?\])?\s*(?:[=<>~!]=?\s*([\w.\-*]+))?", line)
            if m and not line.startswith("-"):
                pairs.append((m.group(1), m.group(2)))
        deps = _deps(eco, pairs, path)
    elif name == "pyproject.toml" and tomllib:
        eco = "pypi"
        data = tomllib.loads(text)
        project = data.get("project", {}).get("name")
        pairs = []
        for d in data.get("project", {}).get("dependencies", []):
            m = re.match(r"([A-Za-z0-9_.\-]+)\s*(?:\[.*?\])?\s*(?:[=<>~!]=?\s*([\w.\-*]+))?", d)
            if m:
                pairs.append((m.group(1), m.group(2)))
        deps = _deps(eco, pairs, path)
    elif name == "package.json":
        eco = "npm"
        data = json.loads(text)
        project = data.get("name")
        pairs = list({**data.get("dependencies", {}), **data.get("devDependencies", {})}.items())
        deps = _deps(eco, [(n, v.lstrip("^~>=<")) for n, v in pairs], path)
    elif name == "pom.xml":
        eco = "maven"
        m = re.search(r"<artifactId>([^<]+)</artifactId>", text)
        project = m.group(1) if m else None
        pairs = re.findall(r"<dependency>.*?<artifactId>([^<]+)</artifactId>(?:.*?<version>([^<]+)</version>)?.*?</dependency>",
                           text, re.S)
        deps = _deps(eco, pairs, path)
    elif name == "go.mod":
        eco = "go"
        m = re.search(r"(?m)^module\s+(\S+)", text)
        project = m.group(1) if m else None
        gov = re.search(r"(?m)^go\s+([\d.]+)", text)
        pairs = re.findall(r"(?m)^\s*([\w./\-]+)\s+v([\w.\-+]+)", text)
        deps = _deps(eco, pairs, path)
        if gov:
            deps.append(dict(ecosystem="go", name="go", version=gov.group(1), manifest=path, crypto=True,
                             note="Go toolchain version declared in go.mod"))
    elif name == "Cargo.toml" and tomllib:
        eco = "cargo"
        data = tomllib.loads(text)
        project = data.get("package", {}).get("name")
        pairs = [(n, v if isinstance(v, str) else v.get("version")) for n, v in data.get("dependencies", {}).items()]
        deps = _deps(eco, pairs, path)
    elif name.endswith(".csproj"):
        eco = "nuget"
        pairs = re.findall(r'<PackageReference\s+Include="([^"]+)"\s+Version="([^"]+)"', text)
        project = os.path.splitext(name)[0]
        deps = _deps(eco, pairs, path)
    else:
        return None
    return dict(kind="manifest", source=path, ecosystem=eco, project=project or os.path.basename(os.path.dirname(path)),
                dependencies=deps)


MANIFEST_NAMES = ("requirements.txt", "pyproject.toml", "package.json", "pom.xml", "go.mod", "Cargo.toml")


def scan_manifests(paths, max_files=5000):
    out, n = [], 0
    for root in paths:
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d not in (".git", "node_modules", "__pycache__", ".venv", "venv", "target")]
            for f in fn:
                if f in MANIFEST_NAMES or (f.startswith("requirements") and f.endswith(".txt")) or f.endswith(".csproj"):
                    n += 1
                    if n > max_files:
                        return out
                    m = parse_manifest(os.path.join(dp, f))
                    if m:
                        out.append(m)
    return out
