param(
    [Parameter(Mandatory)][string]$GamePath,
    [Parameter(Mandatory)][string]$Installer
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$profile = Get-Content -LiteralPath "$root/src/data/windows-build.json" -Raw | ConvertFrom-Json
$game = (Resolve-Path -LiteralPath $GamePath).Path
$installerPath = (Resolve-Path -LiteralPath $Installer).Path
$fixture = Join-Path "$root/build" ("test-" + [guid]::NewGuid())
$null = New-Item -ItemType Directory -Force -Path $fixture
# The installer only requires the executable's name for directory discovery.
$null = New-Item -ItemType File -Path "$fixture/10 Million Pixels.exe"
foreach ($file in $profile.original_sha256.PSObject.Properties) {
    $target = Join-Path $fixture $file.Name
    $null = New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target)
    if (!$file.Value) { continue }
    Copy-Item -LiteralPath (Join-Path $game $file.Name) -Destination $target
}

function Invoke-Installer([string]$Action, [int]$ExpectedCode = 0) {
    & $installerPath $Action $fixture
    if ($LASTEXITCODE -ne $ExpectedCode) { throw "$Action returned $LASTEXITCODE" }
}

Invoke-Installer check
Invoke-Installer install
if (!(Test-Path -LiteralPath (Join-Path $fixture $profile.paths.font))) { throw 'Font component was not installed.' }
Invoke-Installer install 1
# Emulate interruption after one original has already been restored.
$catalog = $profile.paths.catalog
Copy-Item -LiteralPath (Join-Path $game $catalog) -Destination (Join-Path $fixture $catalog) -Force
Invoke-Installer restore
Invoke-Installer check

$bundle = Join-Path $fixture $profile.paths.bundle
[IO.File]::AppendAllText($bundle, 'different build')
$changedHash = (Get-FileHash -LiteralPath $bundle).Hash
Invoke-Installer install 1
if ($changedHash -ne (Get-FileHash -LiteralPath $bundle).Hash -or
    (Test-Path -LiteralPath (Join-Path $fixture $profile.paths.font))) {
    throw 'The installer modified files in an unsupported build.'
}
'Installer, rollback, recoverable interruption, and compatibility checks passed.'
