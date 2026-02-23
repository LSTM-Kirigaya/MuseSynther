"""
Download Qwen3-TTS models to models/ (for MuseSynther / qwen3-tts-rust).
Uses Python requests with retries; optional HuggingFace hub fallback.
Proxy: set HTTP_PROXY/HTTPS_PROXY env, or PROXY_PORT=7897 (default) for http://127.0.0.1:PORT.
"""

import os
import sys

# Prefer shared download helper (retries, timeout)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# Proxy: default port 7897 if not set (set PROXY_PORT=0 or NO_PROXY=1 to disable)
def _setup_proxy():
    if os.environ.get("NO_PROXY") or os.environ.get("no_proxy"):
        return
    if os.environ.get("HTTP_PROXY") or os.environ.get("HTTPS_PROXY"):
        return
    port = os.environ.get("PROXY_PORT", "7897").strip()
    if port and port != "0":
        proxy = f"http://127.0.0.1:{port}"
        os.environ["HTTP_PROXY"] = proxy
        os.environ["HTTPS_PROXY"] = proxy
        print(f"Using proxy: {proxy}")
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
try:
    from download_utils import download_file as _download_file
except ImportError:
    _download_file = None

try:
    import requests
    from tqdm import tqdm
except ImportError:
    print("Install deps: pip install -r requirements.txt")
    sys.exit(1)

# Same file list as qwen3-tts-rust / model_manager
MODELS = {
    "qwen3_tts_codec_encoder.onnx": "https://huggingface.co/kevinwang676/Qwen3-TTS-GGUF/resolve/main/qwen3_tts_codec_encoder.onnx",
    "qwen3_tts_speaker_encoder.onnx": "https://huggingface.co/kevinwang676/Qwen3-TTS-GGUF/resolve/main/qwen3_tts_speaker_encoder.onnx",
    "qwen3_tts_decoder.onnx": "https://huggingface.co/kevinwang676/Qwen3-TTS-GGUF/resolve/main/qwen3_tts_decoder.onnx",
    "qwen3_tts_talker-q4km.gguf": "https://huggingface.co/kevinwang676/Qwen3-TTS-GGUF/resolve/main/qwen3_tts_talker-q4km.gguf",
    "qwen3_tts_predictor-q4km.gguf": "https://huggingface.co/kevinwang676/Qwen3-TTS-GGUF/resolve/main/qwen3_tts_predictor-q4km.gguf",
    "tokenizer.json": "https://huggingface.co/kevinwang676/Qwen3-TTS-GGUF/resolve/main/tokenizer.json",
    "vocab.json": "https://huggingface.co/kevinwang676/Qwen3-TTS-GGUF/resolve/main/vocab.json",
    "merges.txt": "https://huggingface.co/kevinwang676/Qwen3-TTS-GGUF/resolve/main/merges.txt",
}
OPTIONAL = {
    "qwen3_assets.gguf": "https://huggingface.co/kevinwang676/Qwen3-TTS-GGUF/resolve/main/qwen3_assets.gguf",
}

HF_REPO = "kevinwang676/Qwen3-TTS-GGUF"


def download_one(url: str, filepath: str, retries: int = 3) -> bool:
    if os.path.exists(filepath):
        print(f"Skip (exists): {os.path.basename(filepath)}")
        return True
    if _download_file:
        return _download_file(url, filepath, timeout=300, retries=retries)
    # Fallback without download_utils
    print(f"Downloading {os.path.basename(filepath)} ...")
    try:
        r = requests.get(url, stream=True, timeout=60)
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        with open(filepath, "wb") as f, tqdm(desc=os.path.basename(filepath), total=total, unit="iB", unit_scale=True, unit_divisor=1024) as bar:
            for chunk in r.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)
                    bar.update(len(chunk))
        return True
    except Exception as e:
        print(f"Failed {os.path.basename(filepath)}: {e}")
        return False


def try_hf_hub(models_dir: str) -> int:
    """Try huggingface_hub to download files; returns count of newly downloaded."""
    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        return 0
    # 401: repo may be gated; set HF_TOKEN or run: huggingface-cli login
    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    ok = 0
    for filename in MODELS:
        dest = os.path.join(models_dir, filename)
        if os.path.exists(dest):
            continue
        print(f"Trying HF hub: {filename}")
        try:
            path = hf_hub_download(
                repo_id=HF_REPO,
                filename=filename,
                local_dir=models_dir,
                local_dir_use_symlinks=False,
                token=token if token else None,
            )
            if path and os.path.exists(dest):
                ok += 1
        except Exception as e:
            print(f"  HF hub failed: {e}")
    return ok


def main():
    _setup_proxy()
    models_dir = os.path.join(SCRIPT_DIR, "models")
    os.makedirs(models_dir, exist_ok=True)
    print(f"Models dir: {models_dir}\n")

    ok_count = 0
    for filename, url in MODELS.items():
        dest = os.path.join(models_dir, filename)
        if download_one(url, dest):
            ok_count += 1

    if ok_count < len(MODELS):
        got = try_hf_hub(models_dir)
        ok_count += got

    for filename, url in OPTIONAL.items():
        dest = os.path.join(models_dir, filename)
        download_one(url, dest)

    if ok_count == len(MODELS):
        print(f"\nOK: All {len(MODELS)} required files ready.")
        tokenizer_sub = os.path.join(models_dir, "tokenizer", "tokenizer.json")
        if not os.path.exists(tokenizer_sub) and os.path.exists(os.path.join(models_dir, "tokenizer.json")):
            os.makedirs(os.path.dirname(tokenizer_sub), exist_ok=True)
            import shutil
            shutil.copy(os.path.join(models_dir, "tokenizer.json"), tokenizer_sub)
            print("Copied tokenizer.json -> tokenizer/tokenizer.json for qwen3-tts-rust.")
    else:
        print(f"\nOnly {ok_count}/{len(MODELS)} required files downloaded. Check network and retry.")
        sys.exit(1)


if __name__ == "__main__":
    main()
