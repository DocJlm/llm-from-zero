param([Parameter(Mandatory=$true)][string]$MaterialDirectory)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$studyRoot = [IO.Path]::GetFullPath($MaterialDirectory)
$studyLab = [IO.Path]::GetFullPath($PSScriptRoot)
if (-not $studyRoot.StartsWith($studyLab + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { throw 'Material directory must stay inside this lab' }
$studyScripts = Get-Content -LiteralPath (Join-Path $studyRoot 'speech-scripts.json') -Encoding UTF8 -Raw | ConvertFrom-Json
$studyReceipt = Join-Path $studyRoot 'speech-generation.json'
if (Test-Path -LiteralPath $studyReceipt) { throw 'Speech generation receipt already exists' }
$studyVoice = New-Object -ComObject SAPI.SpVoice
$studyToken = @($studyVoice.GetVoices() | Where-Object { $_.Id -eq 'HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices\Tokens\TTS_MS_ZH-CN_HUIHUI_11.0' })
if ($studyToken.Count -ne 1) { throw 'Pinned Huihui desktop voice not present' }
$studyVoice.Voice = $studyToken[0]
$studyVoice.Rate = 0
$studyVoice.Volume = 100
$studyVoice.AllowAudioOutputFormatChangesOnNextSet = $false
$studyFiles = @()
foreach ($studyItem in $studyScripts.items) {
    if ($studyItem.file -notmatch '^speech-(main|correction)\.wav$') { throw 'Unexpected output name' }
    $studyTarget = Join-Path $studyRoot $studyItem.file
    if (Test-Path -LiteralPath $studyTarget) { throw 'Existing speech output must not be overwritten' }
    $studyStream = New-Object -ComObject SAPI.SpFileStream
    $studyStream.Format.Type = 18
    $studyStream.Open($studyTarget, 3, $false)
    try {
        $studyVoice.AudioOutputStream = $studyStream
        $studyStreamNumber = $studyVoice.Speak($studyItem.intended_text, 16)
    } finally { $studyStream.Close() }
    $studyFiles += [ordered]@{file=$studyItem.file; stream_number=$studyStreamNumber; bytes=(Get-Item -LiteralPath $studyTarget).Length; sha256=(Get-FileHash -LiteralPath $studyTarget -Algorithm SHA256).Hash.ToLowerInvariant()}
}
$studyRecord = [ordered]@{origin='Local Windows text-to-speech, original authored script'; voice_id=$studyToken[0].Id; voice_description=$studyToken[0].GetDescription(); language=$studyToken[0].GetAttribute('Language'); sapi_version=(Get-Item -LiteralPath 'C:/Windows/System32/Speech/Common/sapi.dll').VersionInfo.FileVersion; rate=0; volume=100; requested_format=18; format_name='SAFT16kHz16BitMono'; speak_flags=16; microphone_used=$false; network_used=$false; auditory_review=$false; files=$studyFiles}
$studyRecord | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $studyReceipt -Encoding UTF8
$studyRecord | ConvertTo-Json -Depth 8
