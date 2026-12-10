$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech

$inputs = Join-Path (Split-Path -Parent $PSScriptRoot) 'inputs'
$cases = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $inputs 'casos.json') | ConvertFrom-Json
$speech = [System.Speech.Synthesis.SpeechSynthesizer]::new()
$format = [System.Speech.AudioFormat.SpeechAudioFormatInfo]::new(
    16000,
    [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,
    [System.Speech.AudioFormat.AudioChannel]::Mono
)
try {
    $speech.SelectVoice('Microsoft Maria Desktop')
    foreach ($case in $cases) {
        $speech.SetOutputToWaveFile((Join-Path $inputs ($case.id + '.wav')), $format)
        $speech.Speak($case.texto)
        $speech.SetOutputToNull()
    }
} finally {
    $speech.Dispose()
}
