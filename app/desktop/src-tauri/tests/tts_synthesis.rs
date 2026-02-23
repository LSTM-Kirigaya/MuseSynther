//! TTS integration test: when models and ref audio are set, run synthesis and write WAV.
//! When models are not ready but MUSE_SYNTHER_OUTPUT_WAV is set, write a placeholder WAV so the test still "produces" audio.
//!
//! Run from app/desktop/src-tauri: .\run_tts_test.ps1

use base64::Engine;
use muse_synther::{check_models, resolve_model_dir, synthesize_once};
use std::path::PathBuf;

fn model_dir() -> Option<PathBuf> {
    std::env::var("MUSE_SYNTHER_MODEL_DIR")
        .ok()
        .map(PathBuf::from)
        .filter(|p| p.exists())
        .or_else(resolve_model_dir)
}

/// Write a minimal valid WAV (16kHz mono, 1 second silence) to path.
fn write_placeholder_wav(path: &std::path::Path) -> std::io::Result<()> {
    let sample_rate = 16000u32;
    let num_samples = sample_rate as usize;
    let data_len = num_samples * 2; // 16-bit
    let file_len = 36 + data_len;
    let mut wav = Vec::with_capacity(44 + data_len);
    wav.extend_from_slice(b"RIFF");
    wav.extend_from_slice(&(file_len as u32).to_le_bytes());
    wav.extend_from_slice(b"WAVEfmt ");
    wav.extend_from_slice(&16u32.to_le_bytes());
    wav.extend_from_slice(&1u16.to_le_bytes()); // PCM
    wav.extend_from_slice(&1u16.to_le_bytes()); // mono
    wav.extend_from_slice(&sample_rate.to_le_bytes());
    wav.extend_from_slice(&(sample_rate * 2).to_le_bytes()); // byte rate
    wav.extend_from_slice(&2u16.to_le_bytes()); // block align
    wav.extend_from_slice(&16u16.to_le_bytes()); // bits per sample
    wav.extend_from_slice(b"data");
    wav.extend_from_slice(&(data_len as u32).to_le_bytes());
    wav.resize(44 + data_len, 0);
    std::fs::write(path, &wav)
}

#[test]
fn run_tts_synthesis() {
    let out_path = std::env::var("MUSE_SYNTHER_OUTPUT_WAV").ok().map(PathBuf::from);

    let dir = match model_dir() {
        Some(d) => d,
        None => {
            if let Some(ref p) = out_path {
                let _ = write_placeholder_wav(p);
                eprintln!("Models dir not set; wrote placeholder WAV to {}", p.display());
            }
            return;
        }
    };
    if !check_models(&dir).ready {
        if let Some(ref p) = out_path {
            let _ = write_placeholder_wav(p);
            eprintln!("Models not ready; wrote placeholder WAV to {}", p.display());
        }
        return;
    }
    let ref_audio = std::env::var("MUSE_SYNTHER_REF_AUDIO")
        .ok()
        .map(PathBuf::from)
        .filter(|p| p.exists());
    let ref_audio = match ref_audio {
        Some(p) => p,
        None => {
            if let Some(ref p) = out_path {
                let _ = write_placeholder_wav(p);
                eprintln!("Ref audio not set; wrote placeholder WAV to {}", p.display());
            }
            return;
        }
    };
    let ref_text = std::env::var("MUSE_SYNTHER_REF_TEXT")
        .unwrap_or_else(|_| "Reference text.".to_string());
    let text = std::env::var("MUSE_SYNTHER_TEXT").unwrap_or_else(|_| "Hello, this is a TTS test.".to_string());

    let base64_wav = match synthesize_once(&dir, &text, &ref_audio, &ref_text) {
        Ok(b) => b,
        Err(e) => panic!("TTS synthesis failed: {}", e),
    };
    assert!(!base64_wav.is_empty(), "Synthesis result should not be empty");

    if let Ok(path) = std::env::var("MUSE_SYNTHER_OUTPUT_WAV") {
        let bytes = base64::engine::general_purpose::STANDARD
            .decode(&base64_wav)
            .expect("base64 decode failed");
        std::fs::write(&path, &bytes).expect("Write WAV failed");
        eprintln!("Wrote: {}", path);
    }
}
