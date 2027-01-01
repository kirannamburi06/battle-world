"""Run the optional, pinned Windows CPU model beside the Battle World server."""

import argparse
import hashlib
import os
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent / ".venv" / "local-llm"
MODEL_URL = (
    "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/"
    "resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf"
)
RUNTIME_URL = (
    "https://github.com/ggml-org/llama.cpp/releases/download/"
    "b13852/llama-b13852-bin-win-cpu-x64.zip"
)
MODEL_SHA = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
RUNTIME_SHA = "d3d98dda9616ec12ae3da1640e3b677a84c7945a8c1b79fcd5b937a61e8969d8"


def verified(name, url, digest, install):
    path = BASE / name
    if not path.exists():
        if not install:
            raise SystemExit(
                "Missing assets. Run python local_model.py --install first."
            )
        part = path.with_suffix(".part")
        print("Downloading", name, flush=True)
        with urlopen(url, timeout=240) as response, part.open("wb") as output:
            while block := response.read(1024 * 1024):
                output.write(block)
        candidate = part
    else:
        candidate = path
    with candidate.open("rb") as src:
        if hashlib.file_digest(src, "sha256").hexdigest() != digest:
            raise SystemExit(f"Checksum failed for {candidate}. Refusing to start.")
    if candidate != path:
        candidate.replace(path)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", help="Fetch missing assets")
    parser.add_argument(
        "--check", action="store_true", help="Verify assets without serving"
    )
    args = parser.parse_args()
    if sys.platform != "win32":
        raise SystemExit(
            "Use a local compatible endpoint on this platform. See README."
        )
    BASE.mkdir(parents=True, exist_ok=True)
    model = verified("water.gguf", MODEL_URL, MODEL_SHA, args.install)
    runtime = verified("runtime.zip", RUNTIME_URL, RUNTIME_SHA, args.install)
    folder = BASE / "runtime"
    server = folder / "llama-server.exe"
    if args.install or not server.exists():
        with ZipFile(runtime) as z:
            z.extractall(folder)
    if not server.is_file():
        raise SystemExit("Missing llama-server.exe")
    print("Local model and runtime archive verified.", flush=True)
    if args.check:
        return
    env = os.environ.copy()
    if env.get("BW_LLM_KEY"):
        env["LLAMA_API_KEY"] = env["BW_LLM_KEY"]
    command = [
        str(server),
        "-m",
        str(model),
        "--host",
        "127.0.0.1",
        "--port",
        "8097",
        "--alias",
        "qwen2.5-0.5b",
        "-c",
        "2048",
        "-np",
        "1",
        "-t",
        "4",
        "--no-ui",
    ]
    try:
        return subprocess.call(command, cwd=BASE, env=env)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
