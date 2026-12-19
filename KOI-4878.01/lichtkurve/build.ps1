# Aus KOI-4878.01 aufrufen. Vorhandene Releases und Arbeitsordner bleiben erhalten.
param([string]$Python = "python")
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
Push-Location -LiteralPath $root
try {
    foreach ($name in @("release","build","dist")) {
        if (Test-Path -LiteralPath $name) { throw "Ordner existiert bereits: $name" }
    }
    & $Python -c "from archiv import verify; verify(complete=True)"
    if ($LASTEXITCODE -ne 0) { throw "FITS-Dateien fehlen oder sind veraendert." }
    & $Python -c "from pathlib import Path; from lichtkurve.archivdaten import examples; examples(Path('beispiele'))"
    if ($LASTEXITCODE -ne 0) { throw "Bitte die Beispiele mit python -m lichtkurve.archivdaten bereitstellen." }
    New-Item -ItemType Directory -Path build | Out-Null
    & $Python -m lichtkurve.app --icon build\kepler.ico
    if ($LASTEXITCODE -ne 0) { throw "Icon konnte nicht erstellt werden." }
    $icon = (Resolve-Path -LiteralPath 'build\kepler.ico').Path
    & $Python -m PyInstaller --name KeplerLichtkurve --onedir --windowed --noupx `
        --paths . --icon $icon --workpath build --specpath build --distpath dist `
        lichtkurve\app.py
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller fehlgeschlagen." }
    $built = (Resolve-Path -LiteralPath 'dist\KeplerLichtkurve').Path
    if ($built -ne (Join-Path $root 'dist\KeplerLichtkurve')) { throw "Unerwarteter Ausgabepfad" }
    Move-Item -LiteralPath $built -Destination (Join-Path $root 'release')
    New-Item -ItemType Directory -Path 'release\originale' | Out-Null
    New-Item -ItemType Directory -Path 'release\blind\ergebnisse' | Out-Null
    New-Item -ItemType Directory -Path 'release\lichtkurve\ergebnisse' | Out-Null
    Copy-Item -LiteralPath 'lichtkurve\ergebnisse\kontrollen' -Destination 'release\lichtkurve\ergebnisse' -Recurse
    foreach ($kic in @("8644288", "11904151", "11442793")) {
        $src = Join-Path 'beispiele' $kic
        $dest = Join-Path 'release\beispiele' $kic
        New-Item -ItemType Directory -Path $dest | Out-Null
        Copy-Item -LiteralPath (Join-Path $src 'quellen.csv') -Destination $dest
        foreach ($row in (Import-Csv -LiteralPath (Join-Path $src 'quellen.csv'))) {
            if ($row.file -notmatch '^kplr\d{9}-\d{13}_llc\.fits$') { throw "Ungueltige Beispieldatei" }
            Copy-Item -LiteralPath (Join-Path $src $row.file) -Destination $dest
        }
    }
    foreach ($name in @("bls.csv","global96.csv","sign96.csv")) {
        Copy-Item -LiteralPath (Join-Path 'lichtkurve\ergebnisse' $name) -Destination 'release\lichtkurve\ergebnisse'
    }
    Copy-Item -LiteralPath 'quellen.csv' -Destination 'release\quellen.csv'
    Copy-Item -LiteralPath 'blind\ergebnisse\treffer.csv' -Destination 'release\blind\ergebnisse\treffer.csv'
    foreach ($row in (Import-Csv -LiteralPath 'quellen.csv')) {
        if ($row.file -notmatch '^kplr011804437-\d+_(llc\.fits|lpd-targ\.fits\.gz)$') { throw "Dateiname ungueltig" }
        Copy-Item -LiteralPath (Join-Path 'originale' $row.file) -Destination 'release\originale'
    }
    $exe = (Resolve-Path -LiteralPath 'release\KeplerLichtkurve.exe').Path
    $process = Start-Process -FilePath $exe -WindowStyle Hidden -ArgumentList '--self-test' -Wait -PassThru
    if ($process.ExitCode -ne 0) { throw "Selbsttest fehlgeschlagen: $($process.ExitCode)" }
    Write-Output "Selbsttest erfolgreich: $exe"
}
finally {
    Pop-Location
}
