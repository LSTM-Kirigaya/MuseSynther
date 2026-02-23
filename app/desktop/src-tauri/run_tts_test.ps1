# Run TTS integration test: use reference audio/text from assets/, write WAV to output path.
# Default: assets/reference.txt (ref text), assets/reference.mp3 or reference.wav (ref audio; ffmpeg converts mp3 to WAV).
# Prerequisite: complete model conversion in tts-models-setup.
# Usage: .\run_tts_test.ps1  or  .\run_tts_test.ps1 -RefAudio "path\to\ref.wav" -RefText "Reference text"

param(
    [string]$RefAudio = $env:MUSE_SYNTHER_REF_AUDIO,
    [string]$RefText = $env:MUSE_SYNTHER_REF_TEXT
)

$ScriptDir = $PSScriptRoot
$RepoRoot = (Resolve-Path (Join-Path $ScriptDir "..\..\..") -ErrorAction SilentlyContinue).Path
$AssetsDir = Join-Path $RepoRoot "assets"
$ModelDir = (Resolve-Path (Join-Path $RepoRoot "tts-models-setup\models") -ErrorAction SilentlyContinue).Path
$OutputWav = Join-Path $ScriptDir "output_synthesis.wav"

# Default ref text: assets/reference.txt
if (-not $RefText -and (Test-Path (Join-Path $AssetsDir "reference.txt"))) {
    $RefText = (Get-Content (Join-Path $AssetsDir "reference.txt") -Raw).Trim()
}

# Default ref audio: assets/reference.wav or reference.mp3 (convert mp3 to 16kHz mono WAV via ffmpeg)
if (-not $RefAudio) {
    $RefWav = Join-Path $AssetsDir "reference.wav"
    $RefMp3 = Join-Path $AssetsDir "reference.mp3"
    if (Test-Path $RefWav) {
        $RefAudio = $RefWav
    } elseif (Test-Path $RefMp3) {
        $ffmpeg = Get-Command ffmpeg -ErrorAction SilentlyContinue
        if ($ffmpeg) {
            Write-Host "Converting reference.mp3 to reference.wav (16kHz mono)..."
            & ffmpeg -y -i $RefMp3 -ar 16000 -ac 1 $RefWav 2>&1 | Out-Null
            if (Test-Path $RefWav) { $RefAudio = $RefWav }
        } else {
            Write-Host "ffmpeg not found. Install ffmpeg or convert assets/reference.mp3 to assets/reference.wav manually." -ForegroundColor Yellow
        }
    }
}

$env:MUSE_SYNTHER_MODEL_DIR = $ModelDir
$env:MUSE_SYNTHER_OUTPUT_WAV = $OutputWav
if ($RefAudio) { $env:MUSE_SYNTHER_REF_AUDIO = $RefAudio }
if ($RefText) { $env:MUSE_SYNTHER_REF_TEXT = $RefText }

# Add runtime dirs to PATH so cargo test can load onnxruntime.dll / llama.dll
$RuntimeDirs = @(
    (Join-Path $RepoRoot "tts-models-setup\runtime"),
    (Join-Path (Split-Path $RepoRoot -Parent) "qwen3-tts-rust-cgisky\runtime")
)
foreach ($r in $RuntimeDirs) {
    if ($r -and (Test-Path $r)) {
        $env:PATH = "$r;$env:PATH"
        Write-Host "Added to PATH: $r"
    }
}

Write-Host "Model dir:  $ModelDir"
Write-Host "Ref audio:  $RefAudio"
Write-Host "Ref text:   $RefText"
Write-Host "Output WAV: $OutputWav"
Write-Host ""

if (-not $RefAudio -or -not $RefText) {
    Write-Host "Missing ref audio or ref text. Ensure assets/reference.txt and assets/reference.mp3 (or reference.wav) exist, and ffmpeg is installed if using mp3." -ForegroundColor Red
    exit 1
}

Push-Location $ScriptDir
cargo test --test tts_synthesis run_tts_synthesis
$exitCode = $LASTEXITCODE
Pop-Location

if (Test-Path $OutputWav) {
    $len = (Get-Item $OutputWav).Length
    Write-Host ""
    Write-Host "Output audio: $OutputWav" -ForegroundColor Green
    Write-Host "Size: $len bytes"
} else {
    Write-Host ""
    Write-Host "No output file. Ensure tts-models-setup\models has all ONNX/GGUF and tokenizer files." -ForegroundColor Yellow
}
exit $exitCode
