# Semblon

[Windows alpha installation and CLI guide](docs/WINDOWS-ALPHA.md)

Semblon is a local-first Windows desktop app for finding photos in your own archive. Browse by date, open a photo to inspect a detail, or review groups of similar faces. You decide who gets a name. You can leave uncertain matches unknown.

The desktop app and command line share a local SQLite archive. Your original files stay in place when you index a folder.

[Build status](docs/BUILD-STATUS.md) · [Contributing](CONTRIBUTING.md) · [Architecture](docs/ARCHITECTURE.md)

## Try it on Windows

Install Python 3.12 and open PowerShell in the repository root. Run the setup script once, then launch the PySide6 desktop app.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\install-windows.ps1
.\semblon.cmd shell
```

For later launches, double-click `semblon.cmd`. To try visual analysis with a [sample image](docs/evidence/visual-discovery-corpus/a0.png) and no face models, run this from the same directory.

```powershell
.\.venv\Scripts\python.exe -m semblon lab query --image .\docs\evidence\visual-discovery-corpus\a0.png
```

### Face recognition

Supply the YuNet detector and SFace recogniser separately. Follow the [identity pack instructions](docs/IDENTITY-PACK.md) for filenames, placement and verification. Check the models before processing a small test folder. Replace the example path with your own.

```powershell
.\.venv\Scripts\python.exe -m semblon lab models
.\semblon.cmd process "D:\photos\sample"
```

`process` runs in the terminal. Open the desktop app to review the results. The default database is `%LOCALAPPDATA%\Semblon\store.sqlite`. Use `--store` with the same path for processing and viewing if you want a separate test archive.

The [current matching thresholds](semblon/identity_config.py) are provisional. The [earlier face evaluation](docs/FACE-GATES.md) describes a different model and cannot establish accuracy for YuNet and SFace.

## Manual installation

The package declares Python 3.11–3.14. Windows CI uses Python 3.12. To install manually, run these commands from the repository root.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
python -m pip install -r requirements.txt
python -m pip install -e ".[gui]"
semblon --help
```

Optional feature stacks stay separate from the default install. Use either:

```text
python -m pip install -r requirements-optional.txt
```

or selected extras:

```text
python -m pip install -e ".[ocr,clip,pose,translation,capture,sam2]"
```

Optional surfaces map to the runtime imports in code:

- `ocr` → `pytesseract` (and the external `tesseract` binary on `PATH`)
- `clip` / `naming` → `open-clip-torch`, `torch`, optional `transformers`
- `pose` → `mediapipe`
- `translation` → `argostranslate`
- `capture` → `windows-capture`
- `sam2` → install `torch` and `torchvision` from the optional requirements; install the SAM 2 package from the [official repository](https://github.com/facebookresearch/sam2) and provide its local checkpoint/config

Equivalent module entry (same code path):

```text
python -m semblon --help
```

Do **not** run `python semblon\cli.py ...` from inside the package — that breaks imports (`No module named 'semblon'`).

Then use `semblon` directly (after activate), or keep using `semblon.cmd`.

## Commands

Power-user surface (still supported). Happy path above is `process`.

```text
semblon lab profile --image "D:\photos\face.jpg" --out "docs\runtime.md"

semblon process "D:\photos\dump"
semblon process "D:\photos\dump" --store "D:\semblon\store.sqlite"
semblon shell --store "D:\semblon\store.sqlite"

semblon ingest "D:\photos\dump" --store "D:\semblon\store.sqlite"
semblon ingest "D:\photos\dump" --store "D:\semblon\store.sqlite" --reprocess

semblon live --store "D:\semblon\store.sqlite" --source 0 --seconds 5 --hz 1
semblon live --store "D:\semblon\store.sqlite" --source "rtsp://cam/stream" --seconds 0 --hz 5 --reembed-s 2 --retain-s 30

semblon cluster --run RUN_ID --store "D:\semblon\store.sqlite"
semblon export --run RUN_ID --store "D:\semblon\store.sqlite" --views "D:\semblon\views"

semblon review --run RUN_ID --store "D:\semblon\store.sqlite" merge --clusters SURVIVOR DONOR
semblon review --run RUN_ID --store "D:\semblon\store.sqlite" split --cluster CLUSTER_ID --faces FACE_ID
semblon review --run RUN_ID --store "D:\semblon\store.sqlite" ignore --cluster CLUSTER_ID --as not_a_person
semblon review --run RUN_ID --store "D:\semblon\store.sqlite" ignore --face FACE_ID --as singleton
semblon review --run RUN_ID --store "D:\semblon\store.sqlite" note --cluster CLUSTER_ID --text "same person, two groups"

semblon lab observatory freeze --store "D:\semblon\store.sqlite" --run RUN_ID --stage S1 --notes "HUMAN REVIEW SENTENCE"
semblon lab observatory enter --stage S3 --store "D:\semblon\store.sqlite" --run RUN_ID

semblon lab eval create --store "D:\semblon\store.sqlite" --eval-set hard1 --kind confirmatory_hard --pack PACK_ID
semblon lab eval pair --store "D:\semblon\store.sqlite" --eval-set hard1 --faces FACE_A FACE_B --label different --stratum lookalike
semblon lab eval freeze --store "D:\semblon\store.sqlite" --eval-set hard1
semblon lab eval score --store "D:\semblon\store.sqlite" --eval-set confirmatory

semblon identify --face FACE_ID --run RUN_ID --store "D:\semblon\store.sqlite"
semblon identify --image "D:\photos\probe.jpg" --run RUN_ID --store "D:\semblon\store.sqlite"
semblon identify --run RUN_ID --store "D:\semblon\store.sqlite"

semblon inbox --run RUN_ID --store "D:\semblon\store.sqlite"
semblon name --face FACE_ID --as "P4" --run RUN_ID --store "D:\semblon\store.sqlite"

semblon stats --run RUN_ID --store "D:\semblon\store.sqlite"
semblon report --run RUN_ID --store "D:\semblon\store.sqlite" --out "report.md"

semblon memory history --person "Alice" --store "D:\semblon\store.sqlite"
semblon memory together --store "D:\semblon\store.sqlite"
semblon memory events --store "D:\semblon\store.sqlite"
```

`live` runs a real loop: detect → track → selective embed → identify vs named persons. `--seconds 0` keeps running until cancel/SIGINT. `--reembed-s` controls per-track re-embed cadence; `--retain-s` applies rolling retention on that live media. `UNKNOWN` is valid and live faces are never auto-assigned `person_id`.

Quote Windows paths. Put a space between `--out` and the next argument — do not glue `docs\runtime.md` onto another path.

Review suggested groups before naming anyone. Appearance similarity alone cannot establish identity.

## Further reading

- [Product goals](docs/PRODUCT.md) and [roadmap](docs/ROADMAP.md)
- [Runtime and CLI contracts](docs/CONTRACTS.md)
- [Desktop architecture](docs/ARCHITECTURE.md) including the production `semblon shell` entry point. The earlier `tools/s8_toolkit_spike` remains a research spike.

## Licence

Copyright © 2026 Stephen k.

Semblon Desktop's original code is licensed under the [GNU General Public License, version 3 only](LICENSE) (`GPL-3.0-only`). It comes without warranty, to the extent permitted by law.

Third-party code, fonts and model weights retain their own terms. See the [third-party notices](THIRD_PARTY_LICENSES.md) and [model redistribution rules](docs/licenses.md).
