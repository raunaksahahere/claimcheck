"""Build a single-file claimcheck executable for the OS you are running on.

    python packaging/build.py            # -> dist/claimcheck (claimcheck.exe on Windows)
    python packaging/build.py --lite     # rules only: smaller, no semantic layer

Needs: pip install pyinstaller  (and ".[semantic]" for the full build). PyInstaller cannot cross-compile, so run
this on Linux for Linux, Windows for Windows, macOS for macOS. See .github/workflows/release.yml."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lite", action="store_true", help="exclude the optional semantic dependencies")
    a = ap.parse_args()
    cmd = [sys.executable, "-m", "PyInstaller", "--onefile", "--clean", "--noconfirm", "--name", "claimcheck",
           "--distpath", str(ROOT / "dist"), "--workpath", str(ROOT / "build"), "--specpath", str(ROOT / "build"),
           "--paths", str(ROOT / "src"), "--console"]
    if a.lite:
        for m in ("onnxruntime", "tokenizers", "huggingface_hub", "numpy", "fastapi", "uvicorn", "pydantic",
                  "starlette"):
            cmd += ["--exclude-module", m]
    else:
        for m in ("onnxruntime", "tokenizers", "huggingface_hub"):
            cmd += ["--collect-all", m]
        cmd += ["--hidden-import", "claimcheck.semantic", "--exclude-module", "fastapi", "--exclude-module", "uvicorn"]
    cmd.append(str(ROOT / "packaging" / "entry.py"))
    print(" ".join(cmd))
    subprocess.check_call(cmd, cwd=ROOT)
    # license texts of everything bundled; installers ship this file next to the binary
    subprocess.check_call([sys.executable, str(ROOT / "packaging" / "gen_third_party.py"), "--full",
                           str(ROOT / "dist" / "THIRD_PARTY_NOTICES.txt")], cwd=ROOT)


if __name__ == "__main__":
    main()
