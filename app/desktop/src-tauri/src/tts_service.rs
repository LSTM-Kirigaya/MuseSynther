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
