param(
    [Parameter(Mandatory)][string]$GamePath,
    [string]$Python = 'python',
    [string]$Version = '0.1.2'
)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$managed = (Resolve-Path -LiteralPath (Join-Path $GamePath '10 Million Pixels_Data/Managed')).Path
$versionLine = dotnet --list-sdks | Where-Object { $_ -match '^8\.' } | Select-Object -Last 1
if ($versionLine -notmatch '^(\S+) \[(.+)\]$') { throw '.NET SDK 8 is required.' }
$compiler = Join-Path $Matches[2] "$($Matches[1])/Roslyn/bincore/csc.dll"
$refs = @('mscorlib', 'System', 'System.Core', 'netstandard', 'UnityEngine.CoreModule',
    'UnityEngine.TextRenderingModule', 'UnityEngine.TextCoreFontEngineModule',
    'UnityEngine.TextCoreTextEngineModule', 'UnityEngine.UI', 'Unity.TextMeshPro', 'Unity.Localization',
    'Unity.ResourceManager', 'Unity.Addressables', 'Assembly-CSharp') | ForEach-Object { "/r:$managed/$_.dll" }
$sources = @(Get-ChildItem -LiteralPath "$root/font" -Filter '*.cs' | ForEach-Object FullName)
& dotnet $compiler /nologo /target:library /nostdlib+ /deterministic+ "/out:$root/src/data/RussianFont.dll" $refs $sources
if ($LASTEXITCODE -ne 0) { throw 'Font component compilation failed.' }

$options = @('--noconfirm', '--clean', '--onedir', '--name', '10MP-Russian',
    '--collect-data', 'UnityPy', '--collect-data', 'tpk_ar', '--add-data', "$root/src/data:data",
    '--workpath', "$root/build", '--distpath', "$root/dist", '--specpath', "$root/build")
$env:PYINSTALLER_CONFIG_DIR = "$root/build/cache"
& $Python -m PyInstaller @options "$root/src/patcher.py"
if ($LASTEXITCODE -ne 0) { throw 'Installer packaging failed.' }

$app = Join-Path $root 'dist/10MP-Russian'
Copy-Item "$root/Install.cmd", "$root/Restore.cmd", "$root/README.md", "$root/README.ru.md", "$root/LICENSE" $app
& $Python "$root/tools/copy_notices.py" "$app/third-party-notices"
if ($LASTEXITCODE -ne 0) { throw 'Unable to gather third-party notices.' }
Compress-Archive -Path "$app/*" -DestinationPath "$root/dist/10MP-Russian-$Version-windows-x64.zip" -Force
