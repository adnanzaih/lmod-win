"""Build and validate Windows artifacts from the current Git commit."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import uuid
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
HOME = Path(sys.base_prefix)
WHEEL = "lupa-2.9-cp314-cp314-win_amd64.whl"
CSC = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
POWERSHELL = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def release_version(base, tag):
    number = r"(?:0|[1-9][0-9]*)"
    if not re.fullmatch(rf"{number}\.{number}\.{number}", base):
        raise SystemExit("VERSION must be major.minor.patch without leading zeros")
    if tag is None:
        return base
    if not re.fullmatch(rf"v{re.escape(base)}(?:-rc\.[1-9][0-9]*)?", tag):
        raise SystemExit(f"Expected v{base} or v{base}-rc.N with N >= 1")
    return tag[1:]


def sha256(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dependencies(source, offline):
    cache = ROOT / "build/wheels"
    cache.mkdir(parents=True, exist_ok=True)
    lock = source / "requirements-build.txt"
    wheel = cache / WHEEL
    if not wheel.exists() and not offline:
        subprocess.run([sys.executable, "-I", "-m", "pip", "download", "--no-deps",
                        "--require-hashes", "--only-binary=:all:", "-r", lock,
                        "--dest", cache], check=True)
    if not wheel.exists() or sha256(wheel) != lock.read_text().split("sha256:")[1].strip():
        raise SystemExit(f"Missing or invalid locked wheel at {wheel}")
    with ZipFile(wheel) as archive:
        archive.extractall(source / "deps")


def runtime(source, target, version, commit):
    files = {}

    def include(folder, names):
        for name in names:
            files[name] = folder / name

    files["uninstall.py"] = source / "installer/uninstall.py"
    include(source, ["engine.py", "windows.lua", "desktop.py",
                     "shell.ps1", "Lmod.psm1", "README.md", "VERSION", "NOTICE.md", "DEPLOYMENT.md", "Lmod.cmd"])
    include(HOME, ["python.exe", "pythonw.exe", "python314.dll", "python3.dll",
                   "vcruntime140.dll", "vcruntime140_1.dll", "LICENSE.txt"])
    include(HOME, ["DLLs/" + name for name in (
        "zlib1.dll", "_tkinter.pyd", "tk86t.dll", "tcl86t.dll", "_hashlib.pyd",
        "libcrypto-3.dll", "unicodedata.pyd", "_socket.pyd", "select.pyd",
        "_bz2.pyd", "_lzma.pyd", "_queue.pyd", "_ctypes.pyd", "libffi-8.dll")])
    for base, folder in [(HOME, "tcl/tcl8.6"), (HOME, "tcl/tk8.6"), (HOME, "tcl/tcl8"),
                         (source, "modules"), (source, "vendor")]:
        directory = base / folder
        if not directory.is_dir():
            raise FileNotFoundError(directory)
        for file in directory.rglob("*"):
            if file.is_file() and "__pycache__" not in file.parts:
                files[file.relative_to(base).as_posix()] = file
    include(source / "deps", ["lupa/lua54.cp314-win_amd64.pyd", "lupa/__init__.py",
                              "lupa/version.py"])
    files["lupa/LICENSE.txt"] = source / "deps/lupa-2.9.dist-info/licenses/LICENSE.txt"
    # Keep third-party packages and local interpreter customizations out of the bundle.
    excluded = {"site-packages", "test", "idlelib", "ensurepip", "venv", "turtledemo",
                "sitecustomize.py", "usercustomize.py"}
    std = io.BytesIO()
    with ZipFile(std, "w") as lib:
        for file in sorted((HOME / "Lib").rglob("*.py")):
            rel = file.relative_to(HOME / "Lib")
            if rel.parts[0] not in excluded:
                lib.write(file, rel.as_posix())
    metadata = dict(version=version, revision=commit, python=platform.python_version(),
                    architecture="windows-x64", lmod="9.5.1", lupa="2.9", lua="5.4")
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        for name, file in sorted(files.items()):
            archive.write(file, name)
        archive.writestr("python314._pth", "python314.zip\nDLLs\n.\n")
        archive.writestr("python314.zip", std.getvalue())
        archive.writestr("release.json", json.dumps(metadata, indent=2))
        archive.writestr("files.json", json.dumps(archive.namelist() + ["files.json"]))


def verify(source, installer, portable, env):
    installed = source.parent / "extracted setup"
    unpacked = source.parent / "portable copy"
    subprocess.run([installer, "/extract", installed], check=True, timeout=90)
    with ZipFile(portable) as archive:
        archive.extractall(unpacked)
        expected = set(archive.namelist())
    for folder in (installed, unpacked):
        actual = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
        if actual != expected or set(json.loads((folder / "files.json").read_bytes())) != actual:
            raise RuntimeError("Package manifest mismatch")
        for name in expected:
            if sha256(installed / name) != sha256(unpacked / name):
                raise RuntimeError(f"Installer and ZIP differ at {name}")
        for test in ("test_engine.py", "gui_smoke.py"):
            subprocess.run([folder / "python.exe", "-B", source / "tests" / test], env=env,
                           cwd=folder, check=True, timeout=90)
        subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-File",
                        source / "tests/verify.ps1", "-Folder", folder],
                       cwd=folder, env=env, check=True, timeout=90)
    # An existing destination must never be overwritten.
    if subprocess.run([installer, "/extract", installed], timeout=30).returncode == 0:
        raise RuntimeError("Setup accepted a pre-existing destination")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Use build/wheels only")
    parser.add_argument("--release-tag", help="Validate vX.Y.Z or vX.Y.Z-rc.N against VERSION")
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 14) or sys.maxsize < 2**32 or platform.machine() != "AMD64":
        raise SystemExit("Use Windows x64 CPython 3.14 with Tcl/Tk")
    if git("status", "--porcelain"):
        raise SystemExit("Commit or set aside pending changes before packaging HEAD")
    commit = git("rev-parse", "HEAD")
    work = ROOT / "build" / uuid.uuid4().hex[:10]
    work.mkdir(parents=True)
    source = work / "src"
    snapshot = work / "source.zip"
    git("archive", "--format=zip", "-o", str(snapshot), commit)
    with ZipFile(snapshot) as archive:
        archive.extractall(source)
    base = (source / "VERSION").read_text().strip()
    version = release_version(base, args.release_tag)
    if version != base:
        (source / "VERSION").write_text(version + "\n", encoding="ascii")
    dependencies(source, args.offline)
    env = {k: v for k, v in os.environ.items() if not k.startswith(
        ("LMOD", "_MODULETABLE", "__LMOD", "PYTHON", "TCL_", "TK_"))
        and k not in {"MODULEPATH", "LOADEDMODULES", "_LMFILES_", "DEMO", "LEGACY"}}
    release = work / "release"
    release.mkdir()
    prefix = f"LmodWin-{version}-win-x64"
    portable = release / (prefix + "-portable.zip")
    installer = release / (prefix + "-setup.exe")
    runtime(source, portable, version, commit)
    assembly = work / "Version.cs"
    assembly.write_text(f'[assembly:System.Reflection.AssemblyVersion("{base}.0")]\n'
                        f'[assembly:System.Reflection.AssemblyInformationalVersion("{version}+{commit}")]\n')
    subprocess.run([CSC, "/nologo", "/target:winexe", "/platform:x64",
                    f"/resource:{portable},payload", "/r:System.IO.Compression.dll",
                    "/r:System.IO.Compression.FileSystem.dll", f"/out:{installer}",
                    source / "installer/Setup.cs", assembly], check=True)
    verify(source, installer, portable, env)
    (release / "SHA256SUMS.txt").write_text(
        "".join(f"{sha256(p)}  {p.name}\n" for p in [installer, portable]), encoding="ascii")
    dest = ROOT / "dist" / f"{version}-{commit[:10]}"
    dest.parent.mkdir(exist_ok=True)
    if dest.exists():
        dest = dest.with_name(dest.name + "-" + work.name)
    shutil.move(release, dest)
    print(f"Verified {commit} -> {dest}")


if __name__ == "__main__":
    main()
