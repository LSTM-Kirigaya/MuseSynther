"""
在 Qwen3-TTS-GGUF 目录下执行完整转换流程
被 convert_model.ps1 调用，需在 GGUF 仓库根目录运行
"""
import os
import sys
import argparse
import subprocess

SCRIPT_ORDER = [
    "11-Export-Codec-Encoder.py",
    "12-Export-Speaker-Encoder.py",
    "13-Export-Decoder.py",
    "14-Export-Embeddings.py",
    "15-Copy-Tokenizer.py",
    "21-Extract-Talker-Weights.py",
    "22-Prepare-Talker-Tokenizer.py",
    "23-Convert-Talker-GGUF.py",
    "31-Extract-Predictor-Weights.py",
    "32-Prepare-Predictor-Tokenizer.py",
    "33-Convert-Predictor-GGUF.py",
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ExportDir", default="./models", help="Output directory")
    args = parser.parse_args()

    repo_root = os.getcwd()
    if not os.path.exists(os.path.join(repo_root, "qwen3_tts_gguf")):
        repo_root = os.path.dirname(os.path.abspath(__file__))
    if not os.path.exists(os.path.join(repo_root, "qwen3_tts_gguf")):
        print("Error: Run this script from Qwen3-TTS-GGUF repo root")
        sys.exit(1)

    os.chdir(repo_root)
    print(f"Working in: {repo_root}")
    print(f"Export dir: {args.ExportDir}")
    print()

    for i, name in enumerate(SCRIPT_ORDER):
        path = os.path.join(repo_root, name)
        if not os.path.exists(path):
            print(f"[{i+1}/{len(SCRIPT_ORDER)}] Skip {name} (not found)")
            continue
        print(f"[{i+1}/{len(SCRIPT_ORDER)}] Running {name}...")
        try:
            result = subprocess.run(
                [sys.executable, path],
                cwd=repo_root,
                env={**os.environ, "PYTHONPATH": repo_root},
                capture_output=False,
            )
            if result.returncode != 0:
                print(f"  FAILED with code {result.returncode}")
                sys.exit(1)
        except Exception as e:
            print(f"  Exception: {e}")
            sys.exit(1)

    print()
    print("All conversion steps completed successfully.")


if __name__ == "__main__":
    main()
