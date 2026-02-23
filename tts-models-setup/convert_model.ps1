# MuseSynther Qwen3-TTS model conversion (local from official PyTorch weights)
# Usage: .\convert_model.ps1 [-ModelDir "path\to\downloaded\model"]
# If network limited, download Qwen/Qwen3-TTS-12Hz-1.7B-Base manually then pass -ModelDir

param(
    [string]$ModelDir = ""
)

$ErrorActionPreference = "Stop"
$ScriptDir = $PSScriptRoot
$SetupDir = $ScriptDir
$OutputDir = Join-Path $SetupDir "models"
$GGUFRepo = Join-Path $SetupDir "Qwen3-TTS-GGUF"
$ModelCache = Join-Path $env:USERPROFILE ".cache\huggingface\hub"

Write-Host "=== MuseSynther Qwen3-TTS model conversion ===" -ForegroundColor Cyan
Write-Host "Output dir: $OutputDir" -ForegroundColor Gray
Write-Host ""

# 0. Install Python deps
Write-Host "[0/6] Installing Python deps..." -ForegroundColor Yellow
$ea = $ErrorActionPreference
$ErrorActionPreference = "SilentlyContinue"
pip install torch safetensors onnx huggingface_hub numpy gguf -q 2>$null
pip install qwen-tts -q 2>$null
$ErrorActionPreference = $ea

# 1. Clone Qwen3-TTS-GGUF if missing
if (-not (Test-Path $GGUFRepo)) {
    Write-Host "[1/6] Cloning Qwen3-TTS-GGUF..." -ForegroundColor Yellow
    git clone --depth 1 https://github.com/HaujetZhao/Qwen3-TTS-GGUF.git $GGUFRepo
    if ($LASTEXITCODE -ne 0) { exit 1 }
} else {
    Write-Host "[1/6] Qwen3-TTS-GGUF exists, skip clone" -ForegroundColor Green
}

# 2. Resolve model path (download or -ModelDir)
Write-Host ""
$DefaultModelDir = Join-Path $ModelCache "Qwen3-TTS-12Hz-1.7B-Base"
if ($ModelDir) {
    if (Test-Path (Join-Path $ModelDir "model.safetensors")) {
        Write-Host "[2/6] Using model path: $ModelDir" -ForegroundColor Green
        $ActualModelDir = $ModelDir
    } else {
        Write-Host "[2/6] Error: model.safetensors not found at: $ModelDir" -ForegroundColor Red
        Write-Host "  $ModelDir" -ForegroundColor Gray
        exit 1
    }
} elseif (Test-Path (Join-Path $DefaultModelDir "model.safetensors")) {
    Write-Host "[2/6] Model exists: $DefaultModelDir" -ForegroundColor Green
    $ActualModelDir = $DefaultModelDir
} else {
    Write-Host "[2/6] Downloading Qwen3-TTS-12Hz-1.7B-Base..." -ForegroundColor Yellow
    $ModelDir = $DefaultModelDir
    $ea2 = $ErrorActionPreference
    $ErrorActionPreference = "SilentlyContinue"
    pip install huggingface_hub -q 2>$null
    $ErrorActionPreference = $ea2
    $ModelDirFile = Join-Path $SetupDir "model_dir.txt"
    Push-Location $SetupDir
    python -c "from huggingface_hub import snapshot_download; import os; p=snapshot_download('Qwen/Qwen3-TTS-12Hz-1.7B-Base', cache_dir=os.path.expanduser('~/.cache/huggingface/hub'), local_dir=None); open('model_dir.txt','w').write(p)"
    Pop-Location
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $ModelDirFile)) {
        Write-Host "Download failed. Download model manually then run: .\convert_model.ps1 -ModelDir 'your_model_path'" -ForegroundColor Red
        Write-Host "  HuggingFace: https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base" -ForegroundColor Gray
        Write-Host "  ModelScope: https://www.modelscope.cn/models/Qwen/Qwen3-TTS-12Hz-1.7B-Base" -ForegroundColor Gray
        exit 1
    }
    $ActualModelDir = (Get-Content $ModelDirFile -Raw).Trim().Replace('/','\')
    Remove-Item $ModelDirFile -Force -ErrorAction SilentlyContinue
}

# Resolve ActualModelDir from cache/snapshots if not set
if (-not $ActualModelDir) {
    $ModelDirFile = Join-Path $SetupDir "model_dir.txt"
    $PossiblePaths = @()
    if (Test-Path $ModelDirFile) {
        $PossiblePaths = @((Get-Content $ModelDirFile -Raw).Trim().Replace('/','\'))
    }
    $SnapDir = Join-Path $ModelCache "models--Qwen--Qwen3-TTS-12Hz-1.7B-Base\snapshots"
    if (Test-Path $SnapDir) {
        $PossiblePaths += (Get-ChildItem -Path $SnapDir -Directory -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
    }
    $PossiblePaths += @($DefaultModelDir)
    foreach ($p in $PossiblePaths) {
        if ($p -and (Test-Path (Join-Path $p "model.safetensors"))) {
            $ActualModelDir = $p
            break
        }
    }
    if (-not $ActualModelDir) { $ActualModelDir = $DefaultModelDir }
}
Write-Host "Model path: $ActualModelDir" -ForegroundColor Gray

# 2.5 Download speech_tokenizer from HuggingFace if missing
$SpeechTokenizerDir = Join-Path $ActualModelDir "speech_tokenizer"
if (-not (Test-Path $SpeechTokenizerDir)) {
    Write-Host "[2.5/6] Downloading speech_tokenizer from HuggingFace..." -ForegroundColor Yellow
    $DownloadScript = @"
import os
try:
    from huggingface_hub import snapshot_download
    model_dir = r'$ActualModelDir'.replace('/', os.sep)
    snapshot_download('Qwen/Qwen3-TTS-12Hz-1.7B-Base', allow_patterns=['speech_tokenizer/*'], local_dir=model_dir, local_dir_use_symlinks=False)
    print('Downloaded speech_tokenizer')
except Exception as e:
    print('Download failed:', e)
    exit(1)
"@
    $DownloadScript | python
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Download failed (network/SSL). Add speech_tokenizer manually:" -ForegroundColor Yellow
        Write-Host "  1. Open https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base/tree/main/speech_tokenizer" -ForegroundColor Gray
        Write-Host "  2. Download all files into: $ActualModelDir\speech_tokenizer\" -ForegroundColor Gray
        Write-Host "  Or use ModelScope mirror and copy speech_tokenizer to the path above." -ForegroundColor Gray
        exit 1
    }
} else {
    Write-Host "[2.5/6] speech_tokenizer exists, skip" -ForegroundColor Green
}

# 2.6 Fix MASTER_MODEL_DIR in 23-Convert-Talker-GGUF.py
$Script23 = Join-Path $GGUFRepo "23-Convert-Talker-GGUF.py"
if (Test-Path $Script23) {
    (Get-Content $Script23 -Raw) -replace 'MASTER_MODEL_DIR', 'TALKER_MODEL_DIR' | Set-Content $Script23 -Encoding UTF8
}

# 3. Run Python conversion
Write-Host ""
Write-Host "[3/6] Running conversion scripts..." -ForegroundColor Yellow
$ExportConfig = Join-Path $GGUFRepo "export_config.py"
$ModelDirPy = $ActualModelDir.Replace('\','/')
$ExportDirPy = $OutputDir.Replace('\','/')
$ConfigContent = "from pathlib import Path`nMODEL_DIR = r`"$ModelDirPy`"`nEXPORT_DIR = r`"$ExportDirPy`""
Set-Content -Path $ExportConfig -Value $ConfigContent -Encoding UTF8

$ConvertScript = Join-Path $ScriptDir "run_conversion.py"
if (-not (Test-Path $ConvertScript)) {
    Write-Host "Error: run_conversion.py not found" -ForegroundColor Red
    exit 1
}

Push-Location $GGUFRepo
python $ConvertScript --ExportDir $OutputDir 2>&1
$ConvExit = $LASTEXITCODE
Pop-Location
if ($ConvExit -ne 0) { 
    Write-Host "Python conversion failed" -ForegroundColor Red
    exit 1 
}

# 4. Rename decoder (stateful -> standard name)
$StatefulDecoder = Join-Path $OutputDir "qwen3_tts_decoder_stateful.onnx"
$Decoder = Join-Path $OutputDir "qwen3_tts_decoder.onnx"
if ((Test-Path $StatefulDecoder) -and -not (Test-Path $Decoder)) {
    Write-Host ""
    Write-Host "[4/6] Renaming decoder to standard name..." -ForegroundColor Yellow
    Copy-Item $StatefulDecoder $Decoder -Force
    Remove-Item $StatefulDecoder -Force -ErrorAction SilentlyContinue
}

# 5. Quantize GGUF (q4_k_m)
Write-Host ""
Write-Host "[5/6] Quantizing Talker and Predictor to Q4_K_M..." -ForegroundColor Yellow
$LlamaDir = Join-Path $SetupDir "llama.cpp"
$LlamaZip = Join-Path $SetupDir "llama-bin-win.zip"
if (-not (Test-Path (Join-Path $LlamaDir "llama-quantize.exe"))) {
    $QuantizeExe = Get-ChildItem -Path $SetupDir -Filter "llama-quantize.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $QuantizeExe) {
        Write-Host "  Downloading llama.cpp Windows build..."
        Invoke-WebRequest -Uri "https://github.com/ggml-org/llama.cpp/releases/download/b7971/llama-b7971-bin-win-cpu-x64.zip" -OutFile $LlamaZip -UseBasicParsing
        Expand-Archive -Path $LlamaZip -DestinationPath $SetupDir -Force
        $Extracted = Get-ChildItem -Path $SetupDir -Filter "llama-b7971*" -Directory | Select-Object -First 1
        if ($Extracted) {
            $LlamaDir = $Extracted.FullName
        }
    }
}

$Quantize = Get-ChildItem -Path $SetupDir -Filter "llama-quantize.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
if ($Quantize) { $Quantize = $Quantize.FullName }
if ($Quantize -and (Test-Path $Quantize)) {
    $TalkerF16 = Join-Path $OutputDir "qwen3_tts_talker.gguf"
    $TalkerQ4 = Join-Path $OutputDir "qwen3_tts_talker-q4km.gguf"
    $PredictorF16 = Join-Path $OutputDir "qwen3_tts_predictor.gguf"
    $PredictorQ4 = Join-Path $OutputDir "qwen3_tts_predictor-q4km.gguf"
    if (Test-Path $TalkerF16) {
        & $Quantize $TalkerF16 $TalkerQ4 Q4_K_M
        if (Test-Path $TalkerQ4) { Remove-Item $TalkerF16 -Force }
    }
    if (Test-Path $PredictorF16) {
        & $Quantize $PredictorF16 $PredictorQ4 Q4_K_M
        if (Test-Path $PredictorQ4) { Remove-Item $PredictorF16 -Force }
    }
} else {
    Write-Host "  llama-quantize not found, will use F16 if supported" -ForegroundColor Yellow
}

# 6. Pack qwen3_assets.gguf if NPY present
$NpyCount = (Get-ChildItem -Path $OutputDir -Filter "*.npy" -ErrorAction SilentlyContinue).Count
if ($NpyCount -gt 0) {
    Write-Host ""
    Write-Host "[6/6] Packing NPY assets to qwen3_assets.gguf..." -ForegroundColor Yellow
    python (Join-Path $ScriptDir 'convert_assets.py') --input_dir $OutputDir --output_file (Join-Path $OutputDir 'qwen3_assets.gguf')
}

Write-Host ""
Write-Host '=== Conversion done ===' -ForegroundColor Green
Write-Host ('Models saved to: ' + $OutputDir)
$AppDataModels = (Join-Path $env:APPDATA 'MuseSynther') + '\models'
Write-Host ('Copy files above to: ' + $AppDataModels)
Write-Host ""
