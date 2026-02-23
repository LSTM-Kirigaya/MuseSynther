//! TTS 服务：每次合成时加载引擎（TtsEngine 非 Send，无法放入 app state）

use base64::Engine;
use qwen3_tts::{AudioSample, TtsEngine};
use std::path::Path;

/// 单次合成：加载引擎 → 生成 → 返回 base64 WAV → 清理
pub fn synthesize_once(
    model_dir: &std::path::Path,
    text: &str,
    ref_audio_path: &Path,
    ref_text: &str,
) -> Result<String, String> {
    qwen3_tts::load_backends();
    qwen3_tts::init_backend();
    let mut engine = TtsEngine::load(model_dir).map_err(|e| format!("TTS 引擎加载失败: {}", e))?;
    let audio: AudioSample =
        engine.generate(text, ref_audio_path, ref_text).map_err(|e| e.to_string())?;
    let temp = std::env::temp_dir().join(format!("muse_synther_{}.wav", std::process::id()));
    audio.save_wav(&temp).map_err(|e| e.to_string())?;
    let bytes = std::fs::read(&temp).map_err(|e| e.to_string())?;
    let _ = std::fs::remove_file(&temp);
    qwen3_tts::cleanup();
    Ok(base64::engine::general_purpose::STANDARD.encode(&bytes))
}

/// 使用 .qvoice 文件单次合成
pub fn synthesize_with_voice_once(
    model_dir: &std::path::Path,
    text: &str,
    voice_path: &Path,
) -> Result<String, String> {
    let voice = qwen3_tts::VoiceFile::load(voice_path).map_err(|e| e.to_string())?;
    qwen3_tts::load_backends();
    qwen3_tts::init_backend();
    let mut engine = TtsEngine::load(model_dir).map_err(|e| format!("TTS 引擎加载失败: {}", e))?;
    let audio: AudioSample =
        engine.generate_with_voice(text, &voice).map_err(|e| e.to_string())?;
    let temp = std::env::temp_dir().join(format!("muse_synther_{}.wav", std::process::id()));
    audio.save_wav(&temp).map_err(|e| e.to_string())?;
    let bytes = std::fs::read(&temp).map_err(|e| e.to_string())?;
    let _ = std::fs::remove_file(&temp);
    qwen3_tts::cleanup();
    Ok(base64::engine::general_purpose::STANDARD.encode(&bytes))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::PathBuf;

    /// 测试用模型目录：环境变量 MUSE_SYNTHER_MODEL_DIR 或仓库内 tts-models-setup/models
    fn test_model_dir() -> Option<PathBuf> {
        std::env::var("MUSE_SYNTHER_MODEL_DIR")
            .ok()
            .map(PathBuf::from)
            .filter(|p| p.exists())
            .or_else(crate::model_manager::resolve_model_dir)
    }

    /// 仅当模型目录就绪时测试 TtsEngine 加载
    #[test]
    fn tts_engine_load_from_models_dir() {
        let dir = match test_model_dir() {
            Some(d) => d,
            None => return,
        };
        if !crate::model_manager::check_models(&dir).ready {
            return;
        }
        qwen3_tts::load_backends();
        qwen3_tts::init_backend();
        let result = TtsEngine::load(&dir);
        let _ = qwen3_tts::cleanup();
        if let Err(e) = result {
            panic!("TtsEngine::load 失败: {}", e);
        }
    }

    /// 测试语音合成：需设置 MUSE_SYNTHER_MODEL_DIR 与 MUSE_SYNTHER_REF_AUDIO（及可选 MUSE_SYNTHER_REF_TEXT）
    #[test]
    fn tts_synthesize_returns_base64_wav() {
        let dir = match test_model_dir() {
            Some(d) => d,
            None => return,
        };
        if !crate::model_manager::check_models(&dir).ready {
            return;
        }
        let ref_audio = std::env::var("MUSE_SYNTHER_REF_AUDIO")
            .ok()
            .map(PathBuf::from)
            .filter(|p| p.exists());
        let ref_audio = match ref_audio {
            Some(p) => p,
            None => return,
        };
        let ref_text = std::env::var("MUSE_SYNTHER_REF_TEXT")
            .unwrap_or_else(|_| "参考音频的文字内容".to_string());
        let out = synthesize_once(&dir, "你好，这是语音合成测试。", &ref_audio, &ref_text);
        match out {
            Ok(b64) => assert!(!b64.is_empty(), "合成应返回非空 base64 WAV"),
            Err(e) => panic!("合成失败: {}", e),
        }
    }
}
