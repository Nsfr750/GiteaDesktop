#!/usr/bin/env python3
"""
Gitea Desktop - Nuitka build script

Compiles the application to a standalone executable:

- GiteaDesktop.exe  <- main.py (PySide6 GUI)

Usage:
    pip install -r INST/requirements-build.txt
    python INST/compile.py              # folder distribution (RECOMMENDED)
    python INST/compile.py --onefile    # single-file exe (AV false positives!)
    python INST/compile.py --linux      # build Linux binary via Docker
    python INST/compile.py --sign       # also sign the exe (INST/sign.py)

AV NOTE: single-file builders are routinely flagged by antivirus
heuristics (e.g. "Generic.PyInject") because the bootstrap extracts and
loads embedded DLLs at runtime. The default folder build (--standalone)
does not have a bootstrap loader and is flagged far less often; signing
the binaries further reduces the false-positive rate.

Before compiling, INST/clean_pycache.py is executed automatically.
Extra arguments for the signer go in --sign-args (default certificate:
X:\\Certificati\\tuxxle.pfx).

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple

# ------------------------------------------------------------------ constants

INST_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = INST_DIR.parent
DIST_DIR = PROJECT_ROOT / "dist"
CLEANER = INST_DIR / "clean_pycache.py"
SIGNER = INST_DIR / "sign.py"
NSI = INST_DIR / "installer.nsi"
ENTRY = PROJECT_ROOT / "main.py"

MAKENSIS_CANDIDATES = [
    r"C:\NSIS\makensis.exe",
    r"C:\Program Files (x86)\NSIS\Bin\makensis.exe",
    r"C:\Program Files\NSIS\Bin\makensis.exe",
    r"C:\Program Files (x86)\NSIS\makensis.exe",
    r"C:\Program Files\NSIS\makensis.exe",
]

sys.path.insert(0, str(PROJECT_ROOT))
from version import __version__  # noqa: E402

COPYRIGHT = "© Copyright 2024-2026 Nsfr750 - All rights reserved."
COMPANY = "Tuxxle"
PRODUCT = "GiteaDesktop"

IS_WINDOWS = platform.system() == "Windows"
EXE_EXT = ".exe" if IS_WINDOWS else ""
OUT_NAME = f"{PRODUCT}{EXE_EXT}"

ASSETS_DIR = PROJECT_ROOT / "assets"
ICON_PNG = ASSETS_DIR / "gitea.png"
ICON_ICO = ASSETS_DIR / "gitea.ico"
ICON_SIZES = (256, 48, 32, 16)

LINUX_DOCKER_IMAGE = "python:3.12-slim"
LINUX_DEPS = "nuitka ordered-set zstandard PySide6 keyring"


# ------------------------------------------------------------------ helpers


def run_clean_pycache() -> None:
    """Run INST/clean_pycache.py on the project root before compiling."""
    print("=" * 60)
    print("STEP 1: cleaning __pycache__ / .pyc files")
    print("=" * 60)
    result = subprocess.run(
        [sys.executable, str(CLEANER), str(PROJECT_ROOT)], cwd=str(PROJECT_ROOT)
    )
    if result.returncode != 0:
        print("ERROR: clean_pycache.py failed")
        sys.exit(result.returncode)


def ensure_ico() -> Path | None:
    """Generate ``assets/gitea.ico`` from ``gitea.png`` with Wand.

    Regenerates the ICO when missing or older than the PNG. The source
    is center-cropped to a square first. Returns the ICO path, or None
    if the conversion is not possible.
    """
    if not ICON_PNG.exists():
        return None
    if ICON_ICO.exists() and ICON_ICO.stat().st_mtime >= ICON_PNG.stat().st_mtime:
        return ICON_ICO
    try:
        from wand.image import Image
        with Image(filename=str(ICON_PNG)) as base, Image() as ico:
            side = min(base.width, base.height)
            base.crop(left=(base.width - side) // 2,
                      top=(base.height - side) // 2,
                      width=side, height=side)
            for size in ICON_SIZES:
                with base.clone() as frame:
                    frame.resize(size, size)
                    ico.sequence.append(frame)
            ico.format = "ico"
            ico.save(filename=str(ICON_ICO))
        print(f"icona rigenerata: {ICON_ICO}")
        return ICON_ICO
    except Exception as e:  # noqa: BLE001
        print(f"icona .ico non generata ({e}); continuo senza")
        return None


def msvc_available() -> bool:
    """Return True if a usable MSVC toolchain (cl.exe) is installed.

    Checks ``vswhere`` for a Visual Studio / Build Tools installation
    with the C++ workload, falling back to ``cl`` on PATH.
    """
    vswhere = Path(os.environ.get(
        "ProgramFiles(x86)", r"C:\Program Files (x86)")) / \
        r"Microsoft Visual Studio\Installer\vswhere.exe"
    if vswhere.exists():
        try:
            out = subprocess.run(
                [str(vswhere), "-latest", "-products", "*",
                 "-requires",
                 "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                 "-property", "installationPath"],
                capture_output=True, text=True, timeout=10)
            if out.stdout.strip():
                return True
        except OSError:
            pass
    return shutil.which("cl") is not None


def nuitka_cmd(onefile: bool) -> List[str]:
    """Build the Nuitka command line.

    ``--deployment`` disables Nuitka's debugging helpers. On Windows the
    toolchain is MSVC when installed (``--msvc=latest``: output flagged
    less by AV heuristics) or Nuitka's own downloaded MinGW64
    (``--mingw64``: auto-downloaded via ``--assume-yes-for-downloads``).
    """
    cmd = [
        sys.executable,
        "-m",
        "nuitka",
        "--onefile" if onefile else "--standalone",
        f"--output-dir={DIST_DIR}",
        f"--output-filename={OUT_NAME}",
        "--assume-yes-for-downloads",
        "--remove-output",
        "--deployment",
        "--enable-plugin=pyside6",
        f"--company-name={COMPANY}",
        f"--product-name={PRODUCT}",
        f"--file-version={__version__}.0" if IS_WINDOWS else f"--file-version={__version__}",
        f"--product-version={__version__}",
        "--file-description=Gitea Desktop - GitHub Desktop-style Git client for Gitea",
        f"--copyright={COPYRIGHT}",
        # runtime resources
        "--include-package=lang",
        f"--include-data-dir={ASSETS_DIR}=assets",
        # optional/lazy imports (wrapped in try or inside functions)
        "--include-module=keyring",
        "--include-module=qrcode",
        "--include-module=wand",
        str(ENTRY),
    ]
    if IS_WINDOWS:
        cmd.insert(4, "--windows-console-mode=disable")
        if msvc_available():
            cmd.insert(5, "--msvc=latest")
        else:
            cmd.insert(5, "--mingw64")
            print("MSVC non trovato: uso MinGW64 (scaricato da Nuitka)")
        ico = ensure_ico()
        if ico:
            cmd.insert(-1, f"--windows-icon-from-ico={ico}")
    return cmd


def build(onefile: bool) -> Tuple[bool, Optional[Path]]:
    """Compile the application with Nuitka.

    Returns ``(success, exe_path)``: for onefile builds the exe sits
    directly in ``dist/``; for standalone builds inside the
    ``<module>.dist`` folder produced by Nuitka.
    """
    if onefile:
        print("WARNING: --onefile triggers AV heuristics (PyInject-style"
              " detections) because of its self-extracting bootstrap."
              " Prefer the default standalone folder build.")
    cmd = nuitka_cmd(onefile)
    print()
    print("=" * 60)
    print(f"BUILDING {OUT_NAME}  <-  {ENTRY.name}")
    print("=" * 60)
    print(" ".join(cmd))
    print()
    result = subprocess.run(cmd, cwd=str(PROJECT_ROOT))
    ok = result.returncode == 0
    if not ok:
        print(f"FAILED: {OUT_NAME}")
        return False, None
    if onefile:
        exe = DIST_DIR / OUT_NAME
    else:
        exe = DIST_DIR / f"{ENTRY.stem}.dist" / OUT_NAME
    print(f"DONE: {exe}")
    return True, exe if exe.exists() else None


def package_standalone(exe: Path) -> Optional[Path]:
    """Zip the standalone folder for release.

    The on-disk folder keeps Nuitka's name (``main.dist`` — also what
    ``INST/installer.nsi`` packages); inside the zip the files live under
    ``GiteaDesktop/``. Returns the zip path, or None if missing.
    """
    folder = exe.parent
    if not folder.is_dir():
        return None
    import zipfile
    zip_path = DIST_DIR / f"{PRODUCT}-{__version__}-win64.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(folder.rglob("*")):
            if f.is_file():
                z.write(f, f"{PRODUCT}/{f.relative_to(folder)}")
    print(f"Packaged: {zip_path}")
    return zip_path


def build_linux_via_docker(onefile: bool) -> bool:
    """Build the Linux binary inside a Docker container.

    Nuitka cannot cross-compile, so the same compile.py is executed
    inside a python:3.12-slim container with the project mounted at
    /src; the container produces ``GiteaDesktop`` in dist/.
    """
    inner = (
        "pip install -q "
        + LINUX_DEPS
        + " && "
        + f"python INST/compile.py --local{' --onefile' if onefile else ''}"
    )
    cmd = [
        "docker", "run", "--rm",
        "-v", f"{PROJECT_ROOT}:/src",
        "-w", "/src",
        LINUX_DOCKER_IMAGE,
        "bash", "-c", inner,
    ]
    print()
    print("=" * 60)
    print("LINUX BUILD via Docker")
    print("=" * 60)
    print(" ".join(cmd))
    print()
    result = subprocess.run(cmd, cwd=str(PROJECT_ROOT))
    ok = result.returncode == 0
    print(f"{'DONE' if ok else 'FAILED'}: Linux binary in dist/")
    return ok


def sign_exe(sign_args: str, exe: Optional[Path] = None) -> bool:
    """Sign the built executable via INST/sign.py.

    Args:
        sign_args: extra arguments for sign.py (e.g. ``--pfx cert.pfx``);
            empty string lets sign.py use its default certificate.
        exe: executable to sign; defaults to ``dist/GiteaDesktop.exe``
            (sign.py's own default).
    """
    import shlex
    cmd = [sys.executable, str(SIGNER)] + shlex.split(sign_args)
    if exe is not None:
        cmd += ["--exe", str(exe)]
    print()
    print("=" * 60)
    print("SIGNING", exe or OUT_NAME)
    print("=" * 60)
    print(" ".join(cmd))
    print()
    result = subprocess.run(cmd, cwd=str(PROJECT_ROOT))
    ok = result.returncode == 0
    print(f"{'SIGNED' if ok else 'SIGN FAILED'}: {exe or OUT_NAME}")
    return ok


def find_makensis() -> Optional[Path]:
    """Locate ``makensis.exe`` on PATH or in the usual NSIS folders."""
    on_path = shutil.which("makensis")
    if on_path:
        return Path(on_path)
    for c in MAKENSIS_CANDIDATES:
        p = Path(c)
        if p.exists():
            return p
    return None


def build_installer() -> bool:
    """Run makensis on ``INST/installer.nsi`` to produce the Setup exe."""
    makensis = find_makensis()
    if not makensis:
        print("makensis non trovato: installa NSIS (https://nsis.sourceforge.io)")
        return False
    print()
    print("=" * 60)
    print("BUILDING INSTALLER")
    print("=" * 60)
    result = subprocess.run([str(makensis), str(NSI)],
                            cwd=str(PROJECT_ROOT))
    ok = result.returncode == 0
    print(f"{'DONE' if ok else 'FAILED'}: installer")
    return ok


def print_linux_instructions() -> None:
    """Explain how to obtain a Linux binary when Docker is unavailable."""
    print(f"""
NOTE: Nuitka cannot cross-compile. To get the Linux binary either:

  1. Run this script on a Linux machine (or WSL):

       python INST/compile.py            # produces GiteaDesktop in dist/

  2. Use Docker (if installed):

       python INST/compile.py --linux

     which runs the build inside a {LINUX_DOCKER_IMAGE} container.
""")


# ------------------------------------------------------------------ main


def main() -> None:
    """Parse arguments, clean caches and build the executable."""
    parser = argparse.ArgumentParser(
        description="Build the GiteaDesktop executable with Nuitka",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--standalone",
        action="store_true",
        help="folder distribution (default; kept for compatibility)",
    )
    parser.add_argument(
        "--onefile",
        action="store_true",
        help="single-file exe — triggers AV heuristics (PyInject); "
             "prefer the default folder build",
    )
    parser.add_argument(
        "--linux",
        action="store_true",
        help="build the Linux binary inside a Docker container",
    )
    parser.add_argument(
        "--local",
        action="store_true",
        help=argparse.SUPPRESS,  # used by the Docker inner call
    )
    parser.add_argument(
        "--sign",
        action="store_true",
        help="sign the executable with INST/sign.py after a successful build",
    )
    parser.add_argument(
        "--sign-args",
        default="",
        metavar="'ARGS'",
        help="arguments for INST/sign.py (default: certificate in X:\\Certificati)",
    )
    parser.add_argument(
        "--installer",
        action="store_true",
        help="also build the NSIS setup (INST/installer.nsi, needs dist\\main.dist)",
    )
    args = parser.parse_args()

    # Step 0 (always, also inside Docker): clean bytecode caches
    run_clean_pycache()

    DIST_DIR.mkdir(exist_ok=True)

    onefile = args.onefile and not args.standalone

    if args.linux and not args.local:
        if IS_WINDOWS:
            ok = build_linux_via_docker(onefile)
            if not ok:
                print_linux_instructions()
            sys.exit(0 if ok else 1)
        print("--linux ignored: already running on Linux")

    ok, exe = build(onefile)

    if ok and args.sign and IS_WINDOWS:
        ok = sign_exe(args.sign_args, exe)

    zip_path = None
    if ok and exe and not onefile:
        zip_path = package_standalone(exe)

    if ok and args.installer and IS_WINDOWS and not onefile:
        ok = build_installer()

    print()
    print("=" * 60)
    if not ok:
        print(f"BUILD FAILED: {OUT_NAME}")
        sys.exit(1)
    print(f"Binary written to: {DIST_DIR}")
    if exe:
        print(f"  - {exe.relative_to(DIST_DIR)}")
    if zip_path:
        print(f"  - {zip_path.name}")
    print("=" * 60)

    if IS_WINDOWS and not args.linux:
        print_linux_instructions()


if __name__ == "__main__":
    main()
