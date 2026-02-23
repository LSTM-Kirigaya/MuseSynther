"""
Qwen3-TTS 资产转换脚本
参考自 qwen3-tts-rust 项目 assets/convert_assets.py
将散落的 .npy 资产文件打包为单一的 qwen3_assets.gguf，供引擎优先加载。
"""

import argparse
import os
import sys

try:
    import numpy as np
    import gguf
except ImportError:
    print("请先安装依赖: pip install numpy gguf")
    sys.exit(1)


def convert(input_dir: str, output_file: str) -> None:
    print(f"从 {input_dir} 加载 NPY 文件...")

    writer = gguf.GGUFWriter(output_file, "qwen3-assets")

    # 1. Proj Weight & Bias
    proj_weight_path = os.path.join(input_dir, "proj_weight.npy")
    proj_bias_path = os.path.join(input_dir, "proj_bias.npy")

    if os.path.exists(proj_weight_path):
        data = np.load(proj_weight_path).astype(np.float32)
        print(f"  添加 proj.weight: {data.shape}")
        writer.add_tensor("proj.weight", data)
    else:
        print(f"警告: 未找到 {proj_weight_path}")

    if os.path.exists(proj_bias_path):
        data = np.load(proj_bias_path).astype(np.float32)
        print(f"  添加 proj.bias: {data.shape}")
        writer.add_tensor("proj.bias", data)
    else:
        print(f"警告: 未找到 {proj_bias_path}")

    # 2. Text Embeddings
    text_emb_path = os.path.join(input_dir, "text_embedding_projected.npy")
    if os.path.exists(text_emb_path):
        data = np.load(text_emb_path).astype(np.float32)
        print(f"  添加 text_embd: {data.shape}")
        writer.add_tensor("text_embd", data)
    else:
        print(f"警告: 未找到 {text_emb_path}")

    # 3. Codec Embeddings (0-15)
    for i in range(16):
        name = f"codec_embedding_{i}.npy"
        path = os.path.join(input_dir, name)
        if os.path.exists(path):
            data = np.load(path).astype(np.float32)
            print(f"  添加 codec_embd.{i}: {data.shape}")
            writer.add_tensor(f"codec_embd.{i}", data)
        else:
            print(f"警告: 未找到 {path}")

    print(f"正在写入 GGUF 到 {output_file}...")
    writer.write_header_to_file()
    writer.write_kv_data_to_file()
    writer.write_tensors_to_file()
    writer.close()
    print("完成。")


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    default_input = os.path.join(script_dir, "npy_assets")
    default_output = os.path.join(script_dir, "models", "qwen3_assets.gguf")

    parser = argparse.ArgumentParser(
        description="将 Qwen3-TTS 的 NPY 资产打包为 GGUF"
    )
    parser.add_argument(
        "--input_dir",
        type=str,
        default=default_input,
        help="包含 .npy 文件的目录",
    )
    parser.add_argument(
        "--output_file",
        type=str,
        default=default_output,
        help="输出 GGUF 文件路径",
    )

    args = parser.parse_args()
    convert(args.input_dir, args.output_file)


if __name__ == "__main__":
    main()
