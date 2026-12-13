# Semblon Desktop 1.4.1 | Windows alpha candidate

This unsigned test installer targets Windows x64. Windows validation is pending. Use a disposable Windows account or VM and copies of photos. Keep your everyday archive separate. ARM64 has not been validated. Do not disable Windows security controls.

## Install and try it

1. Install 64-bit Python 3.12 with the Windows Python launcher. In PowerShell, check that `py -3.12 --version` works.
2. Extract the kit and check its SHA-256 manifest against the files. Double-click the MSI. It copies Semblon to your user profile. No admin installation is intended.
3. Open Semblon from Start. Leave the setup console open while Python downloads dependencies. Internet is required for initial setup. The MSI omits model weights. [Face setup](IDENTITY-PACK.md) is separate.
4. In the archive add a small test folder. Open a photo, select a region and look for similar photos. Close and reopen Semblon. Confirm that the same originals are available and unchanged.

## PowerShell

From the extracted kit folder, install with a log instead of double-clicking:

```powershell
$msi = (Resolve-Path .\Semblon-1.4.1-code.msi).Path
Get-FileHash $msi -Algorithm SHA256
Start-Process msiexec.exe -ArgumentList "/i `"$msi`" /L*v `"$env:TEMP\Semblon-install.log`"" -Wait -PassThru
```

From an installed copy, run the bootstrap explicitly if first launch has not finished. For the source ZIP, open PowerShell in its extracted root and run the install script there instead of changing directory.

```powershell
Set-Location "$env:LOCALAPPDATA\Programs\Semblon"
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\install-windows.ps1
if ($LASTEXITCODE) { throw 'Setup failed' }
.\semblon.cmd --help
.\semblon.cmd lab models
.\semblon.cmd lab query --image .\docs\evidence\visual-discovery-corpus\a0.png
$store = "$env:LOCALAPPDATA\Semblon\alpha-test.sqlite"
.\semblon.cmd shell --store "$store"
```

After adding photos to that test archive, close the window. People search needs confirmed names. Text search needs OCR results.

```powershell
.\semblon.cmd search --store "$store" --people
.\semblon.cmd search --store "$store" --text "receipt"
.\semblon.cmd lab integrity --store "$store"
$backup = "$store.$(Get-Date -Format yyyyMMdd-HHmmss).bak"
.\semblon.cmd lab backup --store "$store" --out "$backup"
.\semblon.cmd lab restore --from "$backup" --store "$backup.test.sqlite"
.\semblon.cmd lab integrity --store "$backup.test.sqlite"
```

## Upgrade and remove

Close Semblon. Back up the actual archive before upgrading (the default is `%LOCALAPPDATA%\Semblon\store.sqlite`). A database backup does not copy original media. Keep a separate backup of originals. Install the newer MSI, rerun setup to refresh dependencies, then check counts, names, search and integrity. Never open an upgraded database with older software.

Use Windows Settings → Apps → Installed apps → Semblon → Uninstall. The database and originals should remain. A generated .venv can remain in the installation directory. Report failures with Windows version, CPU architecture and redacted setup logs. Keep private photos and databases out of public issues.
