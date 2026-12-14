# Windows, PowerShell. Baut genau eine EXE. Eine vorhandene SQLite-Datei bleibt erhalten.
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $root = (Resolve-Path -LiteralPath $PSScriptRoot).ProviderPath
    $work = Join-Path $root 'build'
    $dist = Join-Path $root 'dist'
    $release = Join-Path $root 'release'
    foreach ($dir in @($work, $dist)) {
        if (Test-Path -LiteralPath $dir) {
            throw "Build-Verzeichnis bereits vorhanden. Inhalt vor dem Neubau prüfen: $dir"
        }
    }
    New-Item -ItemType Directory -Force -Path $release | Out-Null
    New-Item -ItemType Directory -Path $work | Out-Null
    python -m PyInstaller --noconfirm --onefile --windowed --name Exoplaneten --icon "$root\Exoplaneten.ico" --specpath $work --workpath $work --distpath $dist --add-data "$root\Fachliches.md;." --add-data "$root\Feldlexikon.md;." --add-data "$root\Plotideen.md;." --exclude-module numpy --exclude-module PIL --exclude-module matplotlib --exclude-module PyQt5 --exclude-module PyQt6 --exclude-module tkinter "$root\app.py"
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller konnte die Anwendung nicht erstellen.' }
    $exe = Join-Path $release 'Exoplaneten.exe'
    Move-Item -LiteralPath (Join-Path $dist 'Exoplaneten.exe') -Destination $exe -Force
    foreach ($dir in @($work, $dist)) {
        $resolved = (Resolve-Path -LiteralPath $dir).ProviderPath
        if ($resolved -ne $dir -or (Split-Path -Parent $resolved) -ne $root -or
            (Get-Item -LiteralPath $dir).Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) {
            throw "Arbeitsverzeichnis nicht sicher auflösbar: $dir"
        }
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
    Get-Item -LiteralPath $exe | Select-Object FullName, Length
}
finally {
    Pop-Location
}
