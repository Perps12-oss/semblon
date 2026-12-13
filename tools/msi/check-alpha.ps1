# Run from the extracted kit AFTER MSI installation in a disposable Windows profile.
# Uses only a fresh test directory. Does not install, uninstall or delete anything.
$ErrorActionPreference = 'Stop'
$root = Join-Path $env:LOCALAPPDATA 'Programs\Semblon'
$python = Join-Path $root '.venv\Scripts\python.exe'
$work = Join-Path $env:TEMP ('Semblon-test-' + [guid]::NewGuid().ToString('N'))
$photos = Join-Path $work 'Sample photos'
New-Item -ItemType Directory -Path $photos -Force | Out-Null
Write-Host "Test folder: $work"
foreach ($item in 'LICENSE','THIRD_PARTY_LICENSES.md','requirements.lock.txt','tools\assert_one_opencv.py','.semblon-msi-install') {
    if (!(Test-Path -LiteralPath (Join-Path $root $item))) { throw "Missing $item" }
}
if (!(Test-Path -LiteralPath $python)) { throw 'Open Semblon from Start first and let setup finish.' }
Set-Location -LiteralPath $root
function Invoke-AlphaPython {
    & $python @args
    if ($LASTEXITCODE -ne 0) { throw "Python exited with $LASTEXITCODE" }
}
Invoke-AlphaPython -c "import semblon, cv2, PySide6; print(semblon.__version__); assert semblon.__version__ == '1.4.1'"
Invoke-AlphaPython 'tools\assert_one_opencv.py'
Invoke-AlphaPython -c "from PIL import Image; import pathlib,sys; p=pathlib.Path(sys.argv[1]); [Image.new('RGB',(480,320),color).save(p/('sample-%s.png'%i)) for i,color in enumerate(['red','tomato','navy'])]" $photos
$store = Join-Path $work 'test.sqlite'
$before = (Get-ChildItem $photos -File | Get-FileHash).Hash
Write-Host "Add this folder, wait for three photos, try region search, then close the app: $photos"
Invoke-AlphaPython -m semblon shell --store $store
$check = "import sqlite3,sys,pathlib; p=pathlib.Path(sys.argv[1]); assert p.is_file(); db=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True); assert db.execute('pragma integrity_check').fetchone()[0]=='ok'; assert db.execute('select count(*) from media').fetchone()[0]==3"
Invoke-AlphaPython -c $check $store
Invoke-AlphaPython -m semblon lab backup --store $store --out "$store.bak"
Invoke-AlphaPython -m semblon lab restore --from "$store.bak" --store "$store.restored"
Invoke-AlphaPython -c $check "$store.restored"
Write-Host 'Check that all three photos return after restart. Close the app to finish.'
Invoke-AlphaPython -m semblon shell --store $store
Invoke-AlphaPython -c $check $store
$after = (Get-ChildItem $photos -File | Get-FileHash).Hash
if (Compare-Object $before $after) { throw 'Sample files changed' }
Write-Host 'Archive checks passed. Record the visible search and restart results separately.'
Write-Host "After uninstall, verify that this folder and its files remain: $work"
