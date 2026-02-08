# MuseSynther

游戏语音包合成软件：通过图形界面快速为游戏角色制作语音包并部署。当前支持求生之路二（L4D2），架构上兼容多游戏扩展。

- **技术栈**：Tauri 2 + React + Material UI（前端）/ Rust（后端）
- **语音合成**：基于 [qwen3-tts-rust](https://github.com/cgisky1980/Qwen3-TTS-Rust)，纯 Rust，无 Python
- **架构说明**：见 [docs/architecture.md](docs/architecture.md)

## 项目结构

```
MuseSynther/
├── app/
│   └── desktop/           # 桌面端 Tauri 应用
│       ├── frontend/      # 前端（React + Vite + MUI）
│       │   ├── src/
│       │   ├── index.html
│       │   └── package.json
│       ├── src-tauri/     # Rust 后端与 Tauri 配置
│       └── package.json
├── docs/
├── LICENSE                # Apache-2.0
└── README.md
```

## 环境要求

1. **Node.js** 18+、**Rust**（stable）、**npm**
2. **qwen3-tts-rust** 与 MuseSynther 位于同级目录：
   ```
   project/
   ├── MuseSynther/
   └── qwen3-tts-rust/
   ```
3. **Windows**：运行 qwen3-tts 需 `llama.dll`（及可选 `ggml.dll`）在 PATH 或当前目录；ONNX Runtime 见 qwen3-tts-rust 的 `assets/download_dlls.ps1`。

## 快速开始

### 安装依赖

```bash
# 根目录安装前端与桌面端依赖
npm run install:all
```

或进入桌面端目录后安装：

```bash
cd app/desktop
npm run install:all
```

### 开发模式运行

```bash
# 从根目录启动桌面应用（会先启动 frontend 开发服务器，再启动 Tauri）
npm run dev
```

或先进入桌面端目录再启动：

```bash
cd app/desktop
npm run dev
```

首次会编译 Rust 与 qwen3-tts，耗时较长。启动后：

1. **模型检查**：应用会检查 `%AppData%/MuseSynther/models` 是否已有完整权重。
2. **下载权重**：若缺失，点击「自动下载」从 HuggingFace 拉取（纯 Rust 实现）。
3. **测试合成**：选择参考音频（WAV）、填写参考文字与目标文字，点击「合成试听」。

### 构建

```bash
npm run build
```

可执行文件在 `app/desktop/src-tauri/target/release/muse-synther.exe`。若需生成安装包，Tauri 会下载 WiX 等工具，若网络超时可在本地配置后再执行 `npm run build`；仅开发或本地运行时无需安装包。

## 许可证

本项目采用 [Apache License 2.0](LICENSE) 开源协议。
