# MuseSynther 语音合成模型准备

本目录用于下载和预处理 Qwen3-TTS 模型文件，供 MuseSynther 桌面端语音合成后端使用。  
流程参考 [qwen3-tts-rust](https://github.com/kevinwang676/qwen3-tts-rust) 与 [Qwen3-TTS-GGUF](https://github.com/HaujetZhao/Qwen3-TTS-GGUF) 项目。

## 方式一：本地自动转换（推荐，因 HuggingFace 401 无法直接下载）

当应用内「下载模型」出现 HTTP 401 时，需本地从官方权重转换。

### 一键转换

```powershell
cd tts-models-setup
.\convert_model.ps1
```

脚本会自动完成：

1. 克隆 Qwen3-TTS-GGUF 仓库
2. 从 ModelScope 下载 Qwen3-TTS-12Hz-1.7B-Base
3. 导出 ONNX（Codec、Speaker、Decoder）与 GGUF（Talker、Predictor）
4. 量化为 Q4_K_M 以减小体积
5. 打包 NPY 资产为 qwen3_assets.gguf

输出目录：`tts-models-setup/models/`

### 前置条件

- Python 3.8+
- Git
- 约 10GB 磁盘空间（含官方模型与转换产物）

### 网络受限时：手动下载模型

若自动下载失败（如 SSL 错误、401 等），请先手动下载官方模型：

1. **HuggingFace**: https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base  
2. **ModelScope 镜像**: https://www.modelscope.cn/models/Qwen/Qwen3-TTS-12Hz-1.7B-Base  

下载后解压到本地目录（需包含 `model.safetensors`），然后运行：

```powershell
.\convert_model.ps1 -ModelDir "D:\path\to\Qwen3-TTS-12Hz-1.7B-Base"
```

### 转换所需：speech_tokenizer 子目录

导出 Codec 与 Decoder ONNX 时，转换脚本需要 **`speech_tokenizer`** 子目录（Mimi 音频编码器）。若你的模型目录是从部分下载或镜像得到的，可能只有根目录文件而没有该子目录。

- **自动**：运行 `convert_model.ps1` 时，若检测到缺少 `speech_tokenizer`，会尝试从 HuggingFace 拉取该子目录到 `models/speech_tokenizer`。
- **手动**：若网络不可达，请从 [Qwen3-TTS-12Hz-1.7B-Base / speech_tokenizer](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base/tree/main/speech_tokenizer) 下载全部文件，放入 `models/speech_tokenizer/`（或你使用的 `-ModelDir` 下的 `speech_tokenizer`）。使用 ModelScope 等镜像时，请确保下载的是完整仓库并包含该文件夹。

### 部署到 MuseSynther

**方式 A（推荐）**：将 `models/` 下的全部文件复制到：

- Windows: `%APPDATA%\MuseSynther\models`

**方式 B（开发/测试）**：不复制，直接使用本目录的 `models/`：

- 设置环境变量 `MUSE_SYNTHER_MODEL_DIR` 为 `tts-models-setup\models` 的**绝对路径**，应用启动时会优先使用该目录。
- 或在仓库内运行桌面应用时，应用会自动尝试从可执行文件向上查找并使用 `tts-models-setup\models`（若存在且文件齐全）。

**运行 Rust 端 TTS 测试**（需先完成转换并得到完整 `models/`）：

```powershell
cd app\desktop\src-tauri
$env:MUSE_SYNTHER_MODEL_DIR = (Resolve-Path "..\..\..\tts-models-setup\models").Path
# 可选：有参考音频时测试完整合成
# $env:MUSE_SYNTHER_REF_AUDIO = "C:\path\to\clone.wav"
# $env:MUSE_SYNTHER_REF_TEXT = "参考音频的文字内容"
cargo test
```

---

## 使用 qwen3-tts-rust 运行最小语音合成

当 `models/` 内已具备全部所需文件（见下方「必需文件清单」）后，可用两种方式跑通最小语音合成：

**方式 A：MuseSynther 集成测试（推荐）**

在仓库根目录下，使用 `assets/` 中的参考音频与参考文本，生成 WAV 到 `app/desktop/src-tauri/output_synthesis.wav`：

```powershell
cd app\desktop\src-tauri
.\run_tts_test.ps1
```

脚本会自动使用 `tts-models-setup\models` 作为模型目录、`assets\reference.txt` 与 `assets\reference.wav`（或从 reference.mp3 用 ffmpeg 转换）作为参考。

**方式 B：直接运行 qwen3-tts-rust 示例**

本项目已克隆 [cgisky1980/qwen3-tts-rust](https://github.com/cgisky1980/qwen3-tts-rust) 到 **与 MuseSynther 同级的** `qwen3-tts-rust-cgisky`。在该目录下用 **Python 一键准备**（避免 PowerShell 网络问题）：

```powershell
cd path\to\qwen3-tts-rust-cgisky
pip install -r requirements.txt
python prepare.py
```

然后运行示例（模型目录可指向 MuseSynther 的 `tts-models-setup\models`）：

```powershell
.\run.ps1 --model_dir path\to\MuseSynther\tts-models-setup\models --input clone.wav --ref_text "参考音频文字" --text "要合成的句子"
```

若要让 MuseSynther 桌面端使用该克隆，可修改 `app/desktop/src-tauri/Cargo.toml` 中依赖为：`qwen3-tts = { path = "../../../../qwen3-tts-rust-cgisky" }`。

```powershell
cd C:\path\to\qwen3-tts-rust
.\run.ps1 --model_dir C:\path\to\MuseSynther\tts-models-setup\models --input C:\path\to\ref.wav --ref_text "参考音频文字" --text "要合成的句子"
```

两种方式都依赖同一套模型文件（ONNX + GGUF + tokenizer），见下方「必需文件清单」。

---

## 方式二：下载预转换模型（若可用）

若 HuggingFace 可正常访问，**推荐用 Python 下载**（避免 PowerShell 网络/编码问题）：

```powershell
pip install -r requirements.txt
python download_models.py
```

- 脚本内置重试与超时，并会尝试 `huggingface_hub` 作为备用。
- 下载 ONNX Runtime DLL（用于独立运行 qwen3-tts-rust 时）：`python download_onnx_dlls.py --output .\runtime`（或指定目标目录）。

或使用本目录提供的 PowerShell 脚本（会写入 `models/` 并创建 `tokenizer/tokenizer.json`）：

```powershell
.\download_prebuilt.ps1
```

---

## 可选：资产转换（NPY → GGUF）

若 HuggingFace 未提供 `qwen3_assets.gguf`，且你手头有散落的 `.npy` 资产文件，可自行打包：

1. 将 `.npy` 文件放入 `tts-models-setup/npy_assets/` 目录  
2. 运行：

```powershell
python convert_assets.py --input_dir ./npy_assets --output_file ./models/qwen3_assets.gguf
```

---

## 进阶：从 PyTorch Checkpoint 转换

如有官方 Qwen3-TTS PyTorch 权重（如 `Qwen3-TTS.pt` 或 SafeTensors 目录），需要借助 [Qwen3-TTS-GGUF](https://github.com/HaujetZhao/Qwen3-TTS-GGUF) 进行转换。

**1. 导出 ONNX（Codec, Speaker, Decoder）**

在 Qwen3-TTS-GGUF 或 qwen3-tts-rust 的 `assets/scripts` 环境中运行：

```bash
python export_codec_encoder.py --checkpoint Qwen3-TTS.pt --output models/qwen3_tts_codec_encoder.onnx
python export_speaker_encoder.py --checkpoint Qwen3-TTS.pt --output models/qwen3_tts_speaker_encoder.onnx
python export_decoder.py --checkpoint Qwen3-TTS.pt --output models/qwen3_tts_decoder.onnx
```

**2. 转换 GGUF（Talker, Predictor）**

```bash
python convert_talker_gguf.py --checkpoint Qwen3-TTS.pt --output models/qwen3_tts_talker-q4km.gguf --quantize q4_k_m
python convert_predictor_gguf.py --checkpoint Qwen3-TTS.pt --output models/qwen3_tts_predictor-q4km.gguf --quantize q4_k_m
```

具体脚本与参数请参考 [qwen3-tts-rust](https://github.com/kevinwang676/qwen3-tts-rust) 的 `assets/scripts` 及 README。

---

## 必需文件清单

MuseSynther 运行所需模型与资源：

| 文件 | 说明 |
|------|------|
| `qwen3_tts_codec_encoder.onnx` | Codec 编码器 |
| `qwen3_tts_speaker_encoder.onnx` | 说话人编码器 |
| `qwen3_tts_decoder.onnx` | 解码器 |
| `qwen3_tts_talker-q4km.gguf` | Talker 模型 (Q4 量化) |
| `qwen3_tts_predictor-q4km.gguf` | Predictor 模型 (Q4 量化) |
| `tokenizer.json` | 分词器 |
| `vocab.json` | 词表 |
| `merges.txt` | BPE 合并规则 |
| `qwen3_assets.gguf` | 可选，资产打包文件 |

---

## 模型来源

预转换模型来自 [HuggingFace: kevinwang676/Qwen3-TTS-GGUF](https://huggingface.co/kevinwang676/Qwen3-TTS-GGUF)。
