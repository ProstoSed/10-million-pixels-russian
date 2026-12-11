"""Generate the Russian assets from the player's own game files."""

import argparse
import csv
import ctypes
import hashlib
import json
import msvcrt
import os
import re
import struct
import subprocess
import tempfile
import zlib
from ctypes import wintypes
from pathlib import Path

import UnityPy

RESOURCES = Path(__file__).resolve().parent / "data"
BACKUP = ".10mp-ru-backup"
EXE = "10 Million Pixels.exe"
EXPECTED_ROWS = 176


def json_bytes(value):
    return json.dumps(value, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_optional(path):
    return path.read_bytes() if path.is_file() else None


def replace(path, raw):
    if raw is None:
        path.unlink(missing_ok=True)
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        handle.write(raw)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def bundle_crc(env):
    return zlib.crc32(b"".join(file.reader.bytes for file in env.file.files.values()))


def string_tables(env):
    for obj in env.objects:
        if obj.type.name == "MonoBehaviour":
            yield obj, obj.read_typetree()


def translate_bundle(raw, translations):
    env = UnityPy.load(raw)
    seen = set()
    for obj, table in string_tables(env):
        name = table["m_Name"]
        replacements = translations[name]
        rows = table["m_TableData"]
        if name in seen or {str(row["m_Id"]) for row in rows} != replacements.keys():
            raise ValueError(f"Unexpected table keys: {name}")
        seen.add(name)
        for row in rows:
            target = replacements[str(row["m_Id"])]
            tags = r"\{[^}]+\}"
            if not target or re.findall(tags, target) != re.findall(tags, row["m_Localized"]):
                raise ValueError(f"Invalid translation: {name}/{row['m_Id']}")
            row["m_Localized"] = target
        obj.save_typetree(table)

    patched = env.file.save(packer="lz4")
    reopened = UnityPy.load(patched)
    found = {
        table["m_Name"]: {str(r["m_Id"]): r["m_Localized"] for r in table["m_TableData"]}
        for _, table in string_tables(reopened)
    }
    if seen != translations.keys() or found != translations or sum(map(len, found.values())) != EXPECTED_ROWS:
        raise ValueError("The rebuilt bundle failed the round-trip check.")
    return patched, bundle_crc(reopened)


def generate(original, profile):
    paths = profile["paths"]
    catalog, bundle, runtime, assemblies, font = (
        paths[name] for name in ("catalog", "bundle", "runtime", "assemblies", "font")
    )
    translations = json.loads((RESOURCES / "ru.json").read_bytes())
    patched_bundle, crc = translate_bundle(original[bundle], translations)
    binary_catalog = bytearray(original[catalog])
    offset = profile["crc_offset"]
    original_crc = bundle_crc(UnityPy.load(original[bundle]))
    if struct.unpack_from("<II", binary_catalog, offset) != (original_crc, len(original[bundle])):
        raise ValueError("The catalog does not reference the expected bundle CRC and size.")
    struct.pack_into("<II", binary_catalog, offset, crc, len(patched_bundle))

    runtime_json = json.loads(original[runtime])
    runtime_json["root"].append({
        "assemblyName": "RussianFont", "nameSpace": "", "className": "RussianFont",
        "methodName": "Initialize", "loadTypes": 1, "isUnityClass": False,
    })
    assembly_json = json.loads(original[assemblies])
    assembly_json["names"].append("RussianFont.dll")
    assembly_json["types"].append(16)
    return {
        catalog: bytes(binary_catalog), bundle: patched_bundle,
        runtime: json_bytes(runtime_json), assemblies: json_bytes(assembly_json),
        font: (RESOURCES / "RussianFont.dll").read_bytes(),
    }


def check_build(game, profile):
    original = {}
    for name in profile["paths"].values():
        raw = read_optional(game / name)
        actual = digest(raw) if raw is not None else None
        if actual != profile["original_sha256"][name]:
            raise ValueError(f"Unsupported build or already modified file: {name}\n"
                             f"Found SHA-256: {actual}")
        original[name] = raw
    return original


def read_backup(game, backup, profile):
    installed = json.loads((backup / "installed.json").read_bytes())
    paths = profile["paths"].values()
    if installed.keys() != set(paths):
        raise ValueError("The backup manifest does not match this installer.")
    original = {}
    for kind, name in profile["paths"].items():
        expected = profile["original_sha256"][name]
        raw = read_optional(backup / f"{kind}.bin") if expected is not None else None
        if (digest(raw) if raw is not None else None) != expected:
            raise ValueError(f"Invalid backup: {name}")
        current = read_optional(game / name)
        if (digest(current) if current is not None else None) not in (expected, installed[name]):
            raise ValueError(f"File has changed since installation: {name}")
        original[name] = raw
    return original


def apply_files(game, replacements):
    before = {name: read_optional(game / name) for name in replacements}
    touched = []
    try:
        for name, raw in replacements.items():
            replace(game / name, raw)
            touched.append(name)
            if read_optional(game / name) != raw:
                raise OSError(f"Verification failed: {name}")
    except OSError:
        for name in reversed(touched):
            replace(game / name, before[name])
        raise


def ensure_game_is_closed(executable):
    processes = subprocess.check_output(
        ["tasklist.exe", "/FI", f"IMAGENAME eq {EXE}", "/FO", "CSV", "/NH"],
        text=True, errors="replace", creationflags=subprocess.CREATE_NO_WINDOW,
    )
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = wintypes.DWORD, wintypes.BOOL, wintypes.DWORD
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = (
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD),
    )
    kernel.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    for row in csv.reader(processes.splitlines()):
        if not row or row[0].lower() != EXE.lower():
            continue
        handle = kernel.OpenProcess(0x1000, False, int(row[1]))  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            if ctypes.get_last_error() == 87:  # The process exited before it could be opened.
                continue
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            image = ctypes.create_unicode_buffer(32768)
            length = wintypes.DWORD(len(image))
            if not kernel.QueryFullProcessImageNameW(handle, 0, image, ctypes.byref(length)):
                raise ctypes.WinError(ctypes.get_last_error())
            if Path(image.value).resolve() == executable:
                raise ValueError("Close this copy of the game before installing or restoring.")
        finally:
            kernel.CloseHandle(handle)


def run(game, profile, action):
    if not (game / EXE).is_file():
        raise ValueError(f"Select the folder containing {EXE}.")
    if action == "check":
        check_build(game, profile)
        print("Compatible game files verified.")
        return

    ensure_game_is_closed(game / EXE)

    backup = game / BACKUP
    backup.mkdir(exist_ok=True)
    with (backup / "lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        journal = backup / "installed.json"
        if action == "restore":
            originals = read_backup(game, backup, profile)
            apply_files(game, originals)
            journal.unlink()
            print("Original files restored.")
            return
        if journal.exists():
            raise ValueError("A previous installation or interrupted attempt exists. Run restore first.")
        original = check_build(game, profile)
        patched = generate(original, profile)
        for kind, name in profile["paths"].items():
            if original[name] is not None:
                replace(backup / f"{kind}.bin", original[name])
        replace(journal, json_bytes({name: digest(raw) for name, raw in patched.items()}))
        apply_files(game, patched)
        print("Russian localization installed. Select English in the game's language settings.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "restore", "check"))
    parser.add_argument("game", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        game = args.game
        if game is None:
            launcher = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve()
            package = launcher.parent
            game = next((folder for folder in (package, package.parent) if (folder / EXE).is_file()), None)
            if game is None:
                entered = input("Game folder (paste its path): ").strip().strip('"')
                if not entered:
                    raise ValueError(f"Select the folder containing {EXE}.")
                game = Path(entered)
            else:
                print(f"Detected game folder: {game}")
        profile = json.loads((RESOURCES / "windows-build.json").read_bytes())
        run(game.resolve(), profile, args.action)
    except (EOFError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
