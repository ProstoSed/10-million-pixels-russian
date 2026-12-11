# 10 Million Pixels Russian localization

[Инструкция на русском](README.ru.md)

Unofficial Windows patch for a build of 10 Million Pixels with three shipped locale bundles. It replaces 176 strings in the **English** language slot. Japanese and Simplified Chinese remain available. The patch checks the original files by SHA-256, so a newer or different build may be rejected.

## Install

1. Close the game. Download the Windows ZIP [from Releases](https://github.com/ProstoSed/10-million-pixels-russian/releases/latest) and extract it into a folder inside the game directory. In Steam, use **Manage → Browse local files** to find that directory.
2. Open `Install.cmd`. It detects the game if the installer is in the game directory or in a folder directly inside it. If you extract the ZIP elsewhere, paste the path to the directory containing `10 Million Pixels.exe` when prompted.
3. Start the game and select **English** in the language settings.

Use `Restore.cmd` to restore the original files. Keep the in-game-folder backup `.10mp-ru-backup` until you restore. If installation was interrupted, close the game and run Restore before retrying. If the installer reports an unsupported build, open an issue with the reported filename and SHA-256. Please attach no game files.

To update an existing installation, run `Restore.cmd` from the previous release, then install the new one.

## Review the code

- `src/data/ru.json` contains Russian strings keyed by Unity table and entry ID.
- `src/data/windows-build.json` lists the original file hashes and the byte offset of the catalog entry validated for this build.
- `src/patcher.py` validates the originals, rewrites the local string bundle, verifies a round trip, updates the catalog CRC and size, and records the backup before writing.
- `font/RussianFont.cs` adds Arial from Windows as a Cyrillic text fallback in Unity. The release build excludes the test probe.
- `font/StatIconLayout.cs` keeps the icon next to each stat label clear of the rendered text on ball and recall cards.

The release installer builds the replacement resources locally. The repo and release ZIP contain no original game assets or assemblies. The game executable is never run by the installer. No network connection is required to install.

## Build on Windows x64

Use Python 3.13 x64, .NET SDK 8, and a local game installation to supply the Unity references.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
$gameFolder = Read-Host "Paste the path to your game folder"
.\Build-Release.ps1 -GamePath $gameFolder -Python .\.venv\Scripts\python.exe
```

The release is written to `dist/10MP-Russian-0.1.2-windows-x64.zip`. For a direct check from the source directory, run `.\.venv\Scripts\python.exe src\patcher.py check $gameFolder`. The CLI also accepts `install` and `restore`.

Verification for the supported build covers loading all 176 strings in Unity, Cyrillic glyph generation, icon spacing on 39 stat rows and the install/restore cycle.

To check the Windows installer on a throwaway fixture made from your original game files, run:

```powershell
.\tools\Test-Installer.ps1 -GamePath $gameFolder -Installer .\dist\10MP-Russian\10MP-Russian.exe
```

## License

The original installer code and documentation are available under the [MIT License](LICENSE). Bundled dependencies retain their own licenses in `third-party-notices`. The game and its underlying text belong to their respective rights holders. This project is independent of the game developer.
