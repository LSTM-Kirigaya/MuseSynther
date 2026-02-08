//! 模型权重检查与下载（纯 Rust，无 Python）
//! 与 qwen3-tts-rust 的 assets/download_models.py 逻辑等价

use serde::Serialize;
use std::path::Path;

const BASE_URL: &str = "https://huggingface.co/kevinwang676/Qwen3-TTS-GGUF/resolve/main";

/// 必须的模型与资源文件（与 download_models.py 一致）
fn required_files() -> Vec<(&'static str, &'static str)> {
    vec![
        (
            "qwen3_tts_codec_encoder.onnx",
            "qwen3_tts_codec_encoder.onnx",
        ),
        (
            "qwen3_tts_speaker_encoder.onnx",
            "qwen3_tts_speaker_encoder.onnx",
        ),
        ("qwen3_tts_decoder.onnx", "qwen3_tts_decoder.onnx"),
        ("qwen3_tts_talker-q4km.gguf", "qwen3_tts_talker-q4km.gguf"),
        (
            "qwen3_tts_predictor-q4km.gguf",
            "qwen3_tts_predictor-q4km.gguf",
        ),
        ("tokenizer.json", "tokenizer.json"),
        ("vocab.json", "vocab.json"),
        ("merges.txt", "merges.txt"),
    ]
}

/// 可选：若 HuggingFace 提供则下载，否则引擎可能回退 NPY
fn optional_assets_file() -> (&'static str, &'static str) {
    ("qwen3_assets.gguf", "qwen3_assets.gguf")
}

#[derive(Debug, Serialize, Clone)]
pub struct ModelStatus {
    pub model_dir: String,
    pub ready: bool,
    pub missing: Vec<String>,
    pub total_required: usize,
}

/// 检查模型目录是否具备全部必需文件
pub fn check_models(model_dir: &Path) -> ModelStatus {
    let mut missing = Vec::new();
    for (filename, _) in required_files() {
        if !model_dir.join(filename).exists() {
            missing.push(filename.to_string());
        }
    }
    let ready = missing.is_empty();
    ModelStatus {
        model_dir: model_dir.to_string_lossy().to_string(),
        ready,
        missing,
        total_required: required_files().len(),
    }
}

/// 下载单个文件
fn download_file(url: &str, dest: &Path) -> Result<(), String> {
    let client = reqwest::blocking::Client::builder()
        .build()
        .map_err(|e| e.to_string())?;
    let resp = client
        .get(url)
        .send()
        .map_err(|e| e.to_string())?;
    if !resp.status().is_success() {
        return Err(format!("HTTP {}: {}", resp.status(), url));
    }
    let bytes = resp.bytes().map_err(|e| e.to_string())?;
    std::fs::write(dest, &bytes).map_err(|e| e.to_string())?;
    Ok(())
}

/// 确保目录存在
fn ensure_dir(p: &Path) -> Result<(), String> {
    if !p.exists() {
        std::fs::create_dir_all(p).map_err(|e| e.to_string())?;
    }
    Ok(())
}

/// 下载全部必需文件到 model_dir
pub fn download_all_models(model_dir: &Path) -> Result<(), String> {
    ensure_dir(model_dir)?;
    for (filename, url_path) in required_files() {
        let dest = model_dir.join(filename);
        if dest.exists() {
            continue;
        }
        let url = format!("{}/{}", BASE_URL, url_path);
        download_file(&url, &dest)?;
    }
    // 可选：尝试下载 qwen3_assets.gguf（若仓库提供则可用，否则引擎回退 NPY 需用户自行准备）
    let (name, path) = optional_assets_file();
    let dest = model_dir.join(name);
    if !dest.exists() {
        let url = format!("{}/{}", BASE_URL, path);
        let _ = download_file(&url, &dest);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn required_count() {
        assert_eq!(required_files().len(), 8);
    }
}
