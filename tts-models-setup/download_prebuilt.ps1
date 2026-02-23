# Download pre-converted ONNX/GGUF and tokenizer from HuggingFace into models/
# Then create tokenizer/tokenizer.json for qwen3-tts-rust.

$BaseUrl = "https://huggingface.co/kevinwang676/Qwen3-TTS-GGUF/resolve/main"
$ModelsDir = Join-Path $PSScriptRoot "models"
$Files = @(
    "qwen3_tts_codec_encoder.onnx",
    "qwen3_tts_speaker_encoder.onnx",
    "qwen3_tts_decoder.onnx",
    "qwen3_tts_talker-q4km.gguf",
    "qwen3_tts_predictor-q4km.gguf",
    "tokenizer.json",
    "vocab.json",
    "merges.txt"
)

if (-not (Test-Path $ModelsDir)) { New-Item -ItemType Directory -Path $ModelsDir -Force | Out-Null }

foreach ($f in $Files) {
    $dest = Join-Path $ModelsDir $f
    if (Test-Path $dest) { Write-Host "Skip (exists): $f"; continue }
    Write-Host "Downloading $f ..."
    try {
        Invoke-WebRequest -Uri "$BaseUrl/$f" -OutFile $dest -UseBasicParsing
        Write-Host "  OK: $f"
    } catch {
        Write-Host "  Failed: $_"
    }
}

$TokenizerDir = Join-Path $ModelsDir "tokenizer"
if (-not (Test-Path $TokenizerDir)) { New-Item -ItemType Directory -Path $TokenizerDir -Force | Out-Null }
$RootTokenizer = Join-Path $ModelsDir "tokenizer.json"
if (Test-Path $RootTokenizer) {
    $DestTokenizer = Join-Path $TokenizerDir "tokenizer.json"
    if (-not (Test-Path $DestTokenizer)) {
        Copy-Item $RootTokenizer $DestTokenizer -Force
        Write-Host "Copied tokenizer.json to tokenizer/"
    }
}

Write-Host "Done. Models dir: $ModelsDir"
