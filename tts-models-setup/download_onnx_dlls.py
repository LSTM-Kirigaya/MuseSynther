"""
Download ONNX Runtime (CPU) DLLs via Python. Use this when PowerShell
Invoke-WebRequest fails (e.g. TLS/proxy). Extracts DLLs to a runtime directory.
Usage:
  python download_onnx_dlls.py [--output DIR]
  Default output: tts-models-setup/runtime (or qwen3-tts-rust/runtime when run from there).
"""
import argparse
import os
import sys

# Add parent so we can use download_utils from tts-models-setup or from qwen3-tts-rust
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

try:
    from download_utils import download_file, download_zip_and_extract
except ImportError:
    # When run from qwen3-tts-rust/assets, copy logic inline or use local path
    sys.path.insert(0, os.path.join(SCRIPT_DIR, "..", "..", "MuseSynther", "tts-models-setup"))
    try:
        from download_utils import download_file, download_zip_and_extract
    except ImportError:
        print("Please run from MuseSynther/tts-models-setup or ensure download_utils.py is on PATH.")
        sys.exit(1)

ORT_VERSION = "1.23.2"
ORT_URL_CPU = f"https://github.com/microsoft/onnxruntime/releases/download/v{ORT_VERSION}/onnxruntime-win-x64-{ORT_VERSION}.zip"


def main():
    ap = argparse.ArgumentParser(description="Download ONNX Runtime CPU DLLs via Python.")
    ap.add_argument("--output", "-o", default="", help="Output runtime directory (default: script_dir/../runtime)")
    args = ap.parse_args()

    if args.output:
        runtime_dir = os.path.abspath(args.output)
    else:
        # Default: same repo as script (tts-models-setup or qwen3-tts-rust)
        runtime_dir = os.path.join(SCRIPT_DIR, "..", "runtime")
        runtime_dir = os.path.abspath(runtime_dir)

    os.makedirs(runtime_dir, exist_ok=True)
    dll_path = os.path.join(runtime_dir, "onnxruntime.dll")
    if os.path.exists(dll_path):
        print(f"ONNX Runtime DLL already exists: {dll_path}")
        return 0

    print(f"Target: {runtime_dir}")
    print("Downloading ONNX Runtime (CPU) ...")
    # Zip layout: onnxruntime-win-x64-1.23.2/lib/onnxruntime.dll
    ok = download_zip_and_extract(
        ORT_URL_CPU,
        runtime_dir,
        copy_paths=[("lib/onnxruntime.dll", runtime_dir)],
        timeout=120,
    )
    if not ok:
        # Fallback: try extracting by scanning zip
        import tempfile
        import zipfile
        zip_path = os.path.join(tempfile.gettempdir(), "onnxruntime_download.zip")
        if download_file(ORT_URL_CPU, zip_path, timeout=120):
            with zipfile.ZipFile(zip_path, "r") as zf:
                for name in zf.namelist():
                    if name.endswith("onnxruntime.dll"):
                        with zf.open(name) as src:
                            with open(os.path.join(runtime_dir, "onnxruntime.dll"), "wb") as dst:
                                dst.write(src.read())
                        print("Extracted onnxruntime.dll")
                        ok = True
                        break
            try:
                os.remove(zip_path)
            except OSError:
                pass
    if ok:
        print("Done. Place llama.dll / ggml.dll in the same runtime dir if needed.")
    else:
        print("Download failed. Check network or try manual download:", ORT_URL_CPU)
        sys.exit(1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
