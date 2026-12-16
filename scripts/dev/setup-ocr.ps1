param([switch]$VerifyOnly)
$ErrorActionPreference='Stop'
$project=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$root=Join-Path $project 'data/ocr'
$cache=Join-Path $root 'downloads'
$binary=Join-Path $root 'bin/tesseract.exe'
$models=Join-Path $root 'tessdata'
$python=Join-Path $project 'backend/.venv/Scripts/python.exe'

function Get-VerifiedArtifact($Uri,$File,$Expected) {
    if (!(Test-Path -LiteralPath $File) -or (Get-FileHash -LiteralPath $File).Hash -ne $Expected) {
        curl.exe --fail --location --silent --show-error --max-time 420 $Uri -o $File
        if ($LASTEXITCODE -ne 0) { throw "Could not fetch $Uri." }
    }
    if ((Get-FileHash -LiteralPath $File).Hash -ne $Expected) { throw "Checksum mismatch for $File." }
}

if (!$VerifyOnly) {
    New-Item -ItemType Directory -Force $cache,$models,"$root/bin","$root/prepare" | Out-Null
    $installer="$cache/tesseract-5.4.0.exe"
    Get-VerifiedArtifact 'https://github.com/UB-Mannheim/tesseract/releases/download/v5.4.0.20240606/tesseract-ocr-w64-setup-5.4.0.20240606.exe' $installer 'C885FFF6998E0608BA4BB8AB51436E1C6775C2BAFC2559A19B423E18678B60C9'
    Get-VerifiedArtifact 'https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/eng.traineddata' "$models/eng.traineddata" '7D4322BD2A7749724879683FC3912CB542F19906C83BCC1A52132556427170B2'
    Get-VerifiedArtifact 'https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/hin.traineddata' "$models/hin.traineddata" '4C73FFC59D497C186B19D1E90F5D721D678EA6B2E277B719BEE4E2AF12271825'
    Get-VerifiedArtifact 'https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/LICENSE' "$models/LICENSE" 'CFC7749B96F63BD31C3C42B5C471BF756814053E847C10F3EB003417BC523D30'
    if (!(Test-Path -LiteralPath $binary)) {
        Get-VerifiedArtifact 'https://github.com/ip7z/7zip/releases/download/26.06/7z2606-x64.exe' "$cache/7zip-26.06.exe" '9B697F65ECC2D9B0152F5EE96D72DDE522A7827690349D9307935DACF40F42EC'
        $extractArchive = @'
from pathlib import Path
from struct import unpack_from
from sys import argv
from zlib import crc32

original, destination = map(Path, argv[1:])
data = original.read_bytes()
signature = bytes.fromhex('377abcaf271c')
offset = data.find(signature)
while 0 <= offset <= len(data)-32:
    checksum, start, size, metadata = unpack_from('<IQQI', data, offset+8)
    end = offset+32+start+size
    if end <= len(data) and checksum == crc32(data[offset+12:offset+32]) and metadata == crc32(data[offset+32+start:end]):
        destination.write_bytes(data[offset:end])
        break
    offset = data.find(signature,offset+6)
else:
    raise SystemExit('No valid embedded 7-Zip archive')
'@
        $extractArchive | & $python - "$cache/7zip-26.06.exe" "$cache/7zip-tool.7z"
        if ($LASTEXITCODE -ne 0) { throw 'Could not read the portable 7-Zip archive.' }
        tar.exe -xf "$cache/7zip-tool.7z" -C "$root/prepare" 7z.exe 7z.dll License.txt
        if ($LASTEXITCODE -ne 0) { throw 'Could not unpack the portable 7-Zip files.' }
        & "$root/prepare/7z.exe" x -y "-o$root/bin" $installer '*.dll' 'tesseract.exe' 'LICENSE*' 'COPYING*'
        if ($LASTEXITCODE -notin @(0,1)) { throw 'Could not unpack Tesseract binaries.' }
    }
}
if (!(Test-Path -LiteralPath $binary)) { throw 'Tesseract is missing.' }
& $binary --version
if ($LASTEXITCODE -ne 0) { throw 'Tesseract could not start.' }
$result = (& $binary --list-langs --tessdata-dir $models) -join "`n"
if ($LASTEXITCODE -ne 0 -or $result -notmatch '(?m)^eng$' -or $result -notmatch '(?m)^hin$') { throw 'Missing OCR language models.' }
$result
& $python -c 'from PIL import __version__; import pypdfium2; print("Pillow", __version__, "and PDFium are available")'
exit $LASTEXITCODE
