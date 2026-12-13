# Working on Semblon Desktop

## Reproduce a problem

Start with a separate test archive and synthetic media. Report the Git commit, Windows version, CPU architecture, Python version, steps, expected result and actual result. On ARM64, say whether Python runs natively or under x64 emulation.

Keep private photos, face embeddings, model weights, database files and credentials out of issues and commits. Redact personal paths and names in logs and screenshots.

## Run the Windows checks

Use a fresh PowerShell session in the repository root with Python 3.12 installed. These commands mirror the [Windows CI workflow](.github/workflows/ci.yml) in an isolated environment.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
python -m pip install -r requirements-dev.txt
python -m pip install -e ".[dev]"
python -m pip uninstall -y opencv-python opencv-contrib-python
python -m pip install --force-reinstall --no-deps opencv-python-headless==5.0.0.93
python tools/assert_one_opencv.py
python -m pytest -q tests/test_entrypoint.py
python -m pytest -q
```

The test suite can run without private identity weights. For manual face recognition checks, follow the [identity pack guide](docs/IDENTITY-PACK.md).

## Prepare a change

- Check the [build status](docs/BUILD-STATUS.md) and [architecture](docs/ARCHITECTURE.md). Keep UI changes in the PySide6 shell and route domain operations through `Application`.
- Preserve the distinction between a suggested face group and a confirmed person. Include an unknown case when changing review behaviour.
- Add a focused regression test for a bug fix. Describe the user-visible change, commands run, results and any checks still outstanding. For UI changes, include the steps you exercised in the desktop app.

## Licensing contributions

By submitting original code to Semblon Desktop, you agree to license it under the [GNU General Public License, version 3 only](LICENSE) (`GPL-3.0-only`). Submit only work you have the right to contribute. For third-party material, identify its source and licence and preserve its notices.
