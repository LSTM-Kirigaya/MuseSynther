# MuseSynther 架构设计

## 1. 项目概述

MuseSynther 是一款**游戏语音包合成软件**，通过图形界面让用户快速为喜欢的角色制作游戏内语音包并部署。当前主要支持《求生之路二》(L4D2)，架构上预留多游戏扩展能力。

- **前端**: Tauri 2 + 内嵌 WebView（React + TypeScript + Vite）
- **UI 组件**: Material UI (MUI)，遵循 `docs/ui-spec.md` 的「工业集成」视觉规范
- **语音合成后端**: 基于 [qwen3-tts-rust](https://github.com/cgisky1980/Qwen3-TTS-Rust)，纯 Rust 实现，无 Python 依赖，便于分发
- **运行设备**: 支持 CUDA 与 CPU，由用户在选择/设置中切换（后端通过环境或配置传递）

## 2. 整体架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                     MuseSynther (Tauri App)                       │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │  Frontend (React + MUI)                                      │ │
│  │  - 项目/角色管理  - 语音包制作流程  - 权重下载与设备选择       │ │
│  │  - 试听/测试合成  - 导出与部署 (L4D2 VPK 等)                  │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                              │ Tauri Commands / IPC               │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │  Rust Backend (src-tauri)                                   │ │
│  │  - 模型管理: 检查/下载权重 (纯 Rust HTTP，无 Python)          │ │
│  │  - TTS 引擎封装: 调用 qwen3-tts，设备选择 (CPU/CUDA)           │ │
│  │  - 游戏适配层: GameAdapter trait，L4D2 实现                    │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                              │                                    │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │  qwen3-tts-rust (path dependency)                           │ │
│  │  - ONNX: Encoder / SpeakerEncoder / Decoder                  │ │
│  │  - llama.cpp: Talker / Predictor (GGUF)                       │ │
│  │  - 音色克隆、.qvoice、WAV 输出                                │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## 3. 核心模块

### 3.1 前端 (React + MUI)

- **技术栈**: React 18, TypeScript, Vite, Material UI
- **职责**:
  - 应用启动时调用后端检查模型是否完整，缺失时触发下载并展示进度
  - 提供「快速测试合成」：输入文本、可选参考音频与参考文本，试听合成结果
  - 设备选择：CPU / CUDA（通过 Tauri 命令写入配置或环境，供后端加载引擎时使用）
  - 后续扩展：角色/语音包项目管理、按游戏（如 L4D2）的导出与部署流程

### 3.2 Rust 后端 (src-tauri)

- **模型管理 (model_manager)**  
  - 使用与 [qwen3-tts-rust/assets/download_models.py](https://github.com/cgisky1980/Qwen3-TTS-Rust) 等价的 **纯 Rust 实现**（如 `reqwest`）从 HuggingFace 等拉取权重，无需 Python。  
  - 存储路径：可配置（如 `{AppData}/MuseSynther/models` 或项目内 `./models`）。  
  - 启动时检查必要文件是否存在，缺失则自动下载并可选显示进度。

- **TTS 封装 (tts_service)**  
  - 依赖 `qwen3-tts` 库，在引擎加载前根据用户选择设置设备（CPU/CUDA）。  
  - 暴露给前端的命令示例：`check_models`、`download_models`、`synthesize`（文本 + 可选参考音频/参考文本），返回 WAV 路径或 Base64，供前端播放。

- **游戏适配层 (game_adapters)**  
  - 定义统一接口（如 `GameAdapter` trait），按游戏实现「语音包结构 + 导出方式」。  
  - **L4D2 适配器**：参考 [VITS-Voice-Replace-L4D2](https://github.com/wuheyi/vits-uma-genshin-honkai) 的流程，用 Rust 实现等价逻辑：  
    - 输入：角色台词列表（或转录 JSON）、音色（参考音频或 .qvoice）、输出目录  
    - 流程：对每条台词调用 qwen3-tts 合成 → 后处理（如归一化、格式）→ 按 L4D2 目录结构输出并打包为 VPK（可调用外部 `vpk` 工具或后续 Rust 实现）。  
  - 后续其他游戏可新增适配器，复用同一 TTS 与模型管理。

### 3.3 与 qwen3-tts-rust 的集成

- 以 **path 依赖** 引入本地 `qwen3-tts-rust` 项目。  
- 设备选择：  
  - ONNX 部分：qwen3-tts-rust 当前默认 CPU Session；若需 CUDA，可在其侧或本项目中通过 feature/环境变量选择执行提供者。  
  - llama.cpp 部分：通过 `n_gpu_layers`（如 0=CPU，99=全 GPU）控制，由 MuseSynther 在初始化引擎前传入（若 qwen3-tts 暴露该参数）。  
- 权重与资源：与 qwen3-tts-rust 一致（ONNX + GGUF + tokenizer 等）；`qwen3_assets.gguf` 若存在则优先使用，否则回退 NPY（若提供）。

## 4. 求生之路二 (L4D2) 语音包制作流程参考

基于 VITS-Voice-Replace-L4D2 的流程，用 Rust 实现等价逻辑（无 Python）：

1. **输入**  
   - 角色台词：来自游戏转录 JSON（如 `transcription/{name}_{lang}.json`）及 meta（如 `transcription/{name}.meta.json`）。  
   - 音色：参考音频 + 参考文本，或已生成的 `.qvoice` 文件。  
   - 配置：角色名、语言、输出 mod 名等（可对应原 `config/voice_zh.yaml`）。

2. **合成**  
   - 对每条台词调用 qwen3-tts 的 `generate` 或 `generate_with_voice`，得到 WAV。

3. **后处理**  
   - 对齐时长/采样率（与原始 wav 一致）、归一化等（原项目用 pydub/soundfile，可用 Rust 的 `hound` 或类似库实现）。

4. **输出与打包**  
   - 按 L4D2 目录结构写入：`dist/{mod_name}/sound/player/survivor/voice/{name}/`。  
   - 使用 L4D2 Authoring Tools 的 `vpk` 命令或后续 Rust 实现打包为 `.vpk`。

以上流程封装在 **L4D2 GameAdapter** 中，与「多游戏」架构兼容。

## 5. 目录结构

```
MuseSynther/
├── app/
│   └── desktop/             # 桌面端 Tauri 应用
│       ├── frontend/         # 前端 (React + Vite + MUI)
│       │   ├── src/
│       │   │   ├── main.tsx
│       │   │   ├── App.tsx
│       │   │   └── ...
│       │   ├── index.html
│       │   └── package.json
│       ├── src-tauri/
│       │   ├── Cargo.toml   # 依赖 qwen3-tts = { path = "../../../qwen3-tts-rust" }
│       │   ├── tauri.conf.json
│       │   ├── build.rs
│       │   └── src/
│       │       ├── main.rs
│       │       ├── lib.rs
│       │       ├── model_manager.rs
│       │       └── tts_service.rs
│       └── package.json
├── docs/
│   ├── architecture.md
│   └── ui-spec.md
├── LICENSE                  # Apache-2.0
└── README.md
```

## 6. 最小 Demo 行为

- **启动**：检查配置的模型目录下是否具备 qwen3-tts 所需全部文件；若缺则自动下载并显示进度（纯 Rust）。  
- **设备**：设置中可选择 CPU / CUDA（后端据此初始化，若库已支持）。  
- **测试合成**：输入一段文本，可选参考音频与参考文本，点击「合成试听」→ 后端调用 qwen3-tts 生成 WAV → 前端播放或下载。  
- 无 Python 依赖，便于单机与分发包部署。

---

本文档描述整体架构与多游戏扩展思路；L4D2 具体实现细节以 VITS-Voice-Replace-L4D2 与 qwen3-tts-rust 为参考，全部在 Rust 侧实现。
