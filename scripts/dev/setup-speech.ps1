param([switch]$CompareBase)
$ErrorActionPreference = 'Stop'
$root = Join-Path (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path 'data/tools/speech'
New-Item -ItemType Directory -Force -Path $root | Out-Null

function Get-VerifiedFile($url, $name, $sha, $bytes) {
    $target = Join-Path $root $name
    if ((Test-Path -LiteralPath $target) -and (Get-FileHash -LiteralPath $target).Hash -eq $sha) { return $target }
    $temporary = "$target.download"
    curl.exe --fail --location --silent --show-error --max-time 480 --output $temporary $url
    if ($LASTEXITCODE -ne 0 -or (Get-Item -LiteralPath $temporary).Length -ne $bytes -or (Get-FileHash -LiteralPath $temporary).Hash -ne $sha) {
        throw "Integrity check failed for $name. The download was not activated."
    }
    Move-Item -LiteralPath $temporary -Destination $target -Force
    return $target
}

$zip = Get-VerifiedFile 'https://github.com/ggml-org/whisper.cpp/releases/download/v1.8.3/whisper-bin-x64.zip' 'whisper-bin-x64.zip' 'd824b1e37599f882b396e73f1ee0bfd5d0529f700314c48311dcbd00b803321d' 3968674
Expand-Archive -LiteralPath $zip -DestinationPath (Join-Path $root 'whisper-v1.8.3') -Force
$model = Get-VerifiedFile 'https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small-q5_1.bin' 'ggml-small-q5_1.bin' 'ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb' 190085487
if ($CompareBase) {
    Get-VerifiedFile 'https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base-q8_0.bin' 'ggml-base-q8_0.bin' 'c577b9a86e7e048a0b7eada054f4dd79a56bbfa911fbdacf900ac5b567cbb7d9' 81768585
}
Get-VerifiedFile 'https://huggingface.co/ggml-org/whisper-vad/resolve/main/ggml-silero-v6.2.0.bin' 'ggml-silero-v6.2.0.bin' '2aa269b785eeb53a82983a20501ddf7c1d9c48e33ab63a41391ac6c9f7fb6987' 885098
Get-ChildItem -LiteralPath $root -Filter whisper-cli.exe -Recurse | Select-Object FullName
Get-Item -LiteralPath $model | Select-Object FullName,Length
