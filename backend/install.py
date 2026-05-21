import os
import subprocess
import sys
import shutil

def run(cmd):
    print(f"> {cmd}")
    subprocess.check_call(cmd, shell=True)

def main():
    # 1. Check Python
    if sys.version_info < (3, 8):
        print("Python 3.8+ is required")
        sys.exit(1)

    # 2. Check uv
    if shutil.which("uv") is None:
        print("uv not found. Installing uv...")
        run("pip install --upgrade uv")

    # 3. Sync dependencies
    if not os.path.exists("pyproject.toml"):
        print("pyproject.toml not found. Run from project root.")
        sys.exit(1)

    print("Installing dependencies with uv...")
    run("uv sync")

    print("Setup complete ✅")

if __name__ == "__main__":
    main()