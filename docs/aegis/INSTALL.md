# Installing and building AEGIS

## Run from source (Windows 10/11 or Linux)
Requires Python 3.11–3.13 (tested on 3.13).

```bash
git clone <repo> && cd rsa_repo
python -m venv .venv
# Linux:   . .venv/bin/activate
# Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt          # exact tested versions: requirements-lock.txt
python -m aegis                          # starts the desktop application
```
On Linux, Qt needs the system libraries `libegl1 libxkbcommon0 libgl1 libdbus-1-3 libfontconfig1` (Debian/Ubuntu
package names). Optional: `pip install fpylll` enables the LLL/BKZ experiment in the Research Laboratory.

Data location: `%LOCALAPPDATA%\AEGIS` on Windows and `$XDG_DATA_HOME/aegis` (default `~/.local/share/aegis`) on
Linux. Set `AEGIS_HOME` to override, for example to keep an engagement on an encrypted volume.

## Tests
```bash
PYTHONPATH=.:SOURCE QT_QPA_PLATFORM=offscreen python -m pytest -q          # 25 tests, ~30 s
PYTHONPATH=.:SOURCE QT_QPA_PLATFORM=offscreen python -m pytest -q -m "not slow"
```
(On Windows PowerShell: `$env:PYTHONPATH="$PWD;$PWD\SOURCE"`.) The Phase 1–3 suites are unchanged:
`python TESTS/run_all.py`, `python TESTS/test_phase3.py`.

## Linux bundle (built and smoke-tested)
```bash
packaging/build_linux.sh       # venv, tests, PyInstaller, deterministic tar.gz + SHA-256
./dist/AEGIS/AEGIS             # GUI;  ./dist/AEGIS/AEGIS --help for the CLI
```
The bundle built in this environment is about 490 MB unpacked (163 MB .tar.gz), mostly Qt. It was checked with
`--version`, `demo load`, `report`, `verify`, `gnfs --bits 56` and GUI start-up under `QT_QPA_PLATFORM=offscreen`.

## Windows build (instructions provided; not built here)
In PowerShell, from the repository root:
```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\packaging\build_windows.ps1
```
This creates `.venv-build`, installs dependencies, runs the tests, runs PyInstaller with `packaging/aegis.spec`
(windowed executable with version resource) and writes `dist\AEGIS-windows-x64.zip` with its SHA-256. **Sign
`dist\AEGIS\AEGIS.exe` with your organisation's code-signing certificate before distribution.** The GitHub Actions
workflow `.github/workflows/aegis-build.yml` builds and smoke-tests on `windows-2022` and `ubuntu-24.04` and
uploads both bundles plus the SBOM.

Blocker recorded: the development environment for this release is a Linux container, and PyInstaller cannot
cross-compile Windows executables. The Windows path has therefore not been executed by the developers.

## SBOM
`python tools/make_sbom.py` writes `sbom.cdx.json` (CycloneDX 1.5) for the interpreter's installed dependency tree.

## Uninstall
Delete the application folder and the data directory above. AEGIS writes nothing else (no registry keys, no
services).
