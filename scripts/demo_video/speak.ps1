param([Parameter(Mandatory)][string]$Jobs)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$settings = Get-Content -LiteralPath $Jobs -Raw -Encoding UTF8 | ConvertFrom-Json
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
  if ($settings.voice) { $voice.SelectVoice($settings.voice) }
  $voice.Rate = $settings.rate
  $format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(
    16000,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono)
  foreach ($job in $settings.lines) {
    $voice.SetOutputToWaveFile($job.path,$format)
    try { $voice.Speak($job.text) } finally { $voice.SetOutputToNull() }
  }
  Write-Output $voice.Voice.Name
} finally { $voice.Dispose() }
