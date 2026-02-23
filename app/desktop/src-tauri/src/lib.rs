mod model_manager;
mod tts_service;

// 供集成测试或外部调用：模型目录解析、状态检查、单次合成
pub use model_manager::{check_models, resolve_model_dir, ModelStatus};
pub use tts_service::synthesize_once;

use model_manager::download_all_models;
use std::path::PathBuf;
use tauri::Manager;

/// 获取应用使用的模型目录（持久化）
/// 优先使用环境变量 MUSE_SYNTHER_MODEL_DIR，其次仓库内 tts-models-setup/models，最后为 AppData
fn get_model_dir(app: &tauri::AppHandle) -> Result<PathBuf, String> {
    if let Ok(ref s) = std::env::var("MUSE_SYNTHER_MODEL_DIR") {
        let p = PathBuf::from(s);
        if p.exists() {
            return Ok(p);
        }
    }
    if let Some(setup_dir) = resolve_model_dir() {
        if check_models(&setup_dir).ready {
            return Ok(setup_dir);
        }
    }
    let base = app
        .path()
        .app_data_dir()
        .map_err(|e| e.to_string())?;
    let dir = base.join("MuseSynther").join("models");
    if !dir.exists() {
        std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    }
    Ok(dir)
}

#[tauri::command]
fn check_models_command(app: tauri::AppHandle) -> Result<ModelStatus, String> {
    let dir = get_model_dir(&app)?;
    Ok(check_models(&dir))
}

#[tauri::command]
fn download_models_command(app: tauri::AppHandle) -> Result<(), String> {
    let dir = get_model_dir(&app)?;
    download_all_models(&dir)
}

#[tauri::command]
fn get_model_dir_command(app: tauri::AppHandle) -> Result<String, String> {
    let dir = get_model_dir(&app)?;
    Ok(dir.to_string_lossy().to_string())
}

/// 合成语音：text + 参考音频路径 + 参考文本。返回 base64 编码的 WAV。
#[tauri::command]
fn synthesize_command(
    app: tauri::AppHandle,
    text: String,
    ref_audio_path: String,
    ref_text: String,
) -> Result<String, String> {
    let model_dir = get_model_dir(&app)?;
    tts_service::synthesize_once(&model_dir, &text, PathBuf::from(ref_audio_path).as_path(), &ref_text)
}

/// 使用 .qvoice 文件合成
#[tauri::command]
fn synthesize_with_voice_command(
    app: tauri::AppHandle,
    text: String,
    voice_path: String,
) -> Result<String, String> {
    let model_dir = get_model_dir(&app)?;
    tts_service::synthesize_with_voice_once(&model_dir, &text, PathBuf::from(voice_path).as_path())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_fs::init())
        .setup(|_app| Ok(()))
        .invoke_handler(tauri::generate_handler![
            check_models_command,
            download_models_command,
            get_model_dir_command,
            synthesize_command,
            synthesize_with_voice_command,
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
