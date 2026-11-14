param(
    [Parameter(Mandatory=$true)][string] $OutputFile
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime]
$null = [Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]

$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and
        $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation' + [char]96 + '1' } |
    Select-Object -First 1
if (-not $asTask) { throw 'Could not find WinRT async bridge.' }

function Wait-OcrOperation($Operation, [Type] $ResultType) {
    $task = $asTask.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
    $task.Wait()
    return $task.Result
}
$lang = [Windows.Globalization.Language]::new('en-US')
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
if (-not $engine) { throw 'English Windows OCR language resources are unavailable.' }

$pages = foreach ($index in 0,1) {
    $source = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot "pages/page-$index.png"))
    $file = Wait-OcrOperation ([Windows.Storage.StorageFile]::GetFileFromPathAsync($source)) ([Windows.Storage.StorageFile])
    $stream = Wait-OcrOperation ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    try {
        $decoder = Wait-OcrOperation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap = Wait-OcrOperation ($decoder.GetSoftwareBitmapAsync([Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8,[Windows.Graphics.Imaging.BitmapAlphaMode]::Ignore)) ([Windows.Graphics.Imaging.SoftwareBitmap])
        try {
            $result = Wait-OcrOperation ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
            $lines = @(foreach ($line in $result.Lines) {
                $words = @(foreach ($word in $line.Words) {
                    $r = $word.BoundingRect
                    [ordered]@{text=$word.Text; box=@($r.X,$r.Y,($r.X+$r.Width),($r.Y+$r.Height))}
                })
                [ordered]@{text=$line.Text; words=$words}
            })
            $hash = [Security.Cryptography.SHA256]::Create()
            try {
                $digest = [BitConverter]::ToString($hash.ComputeHash([IO.File]::ReadAllBytes($source))).Replace('-', '').ToLowerInvariant()
            } finally { $hash.Dispose() }
            [ordered]@{index=$index; image_sha256=$digest; lines=$lines}
        } finally { $bitmap.Dispose() }
    } finally { $stream.Dispose() }
}
$record = [ordered]@{engine='Windows.Media.Ocr'; language=$engine.RecognizerLanguage.LanguageTag; windows_build=[Environment]::OSVersion.Version.Build; pages=@($pages)}
$dest = [IO.Path]::GetFullPath($OutputFile)
[IO.File]::WriteAllText($dest, ($record | ConvertTo-Json -Depth 9), [Text.UTF8Encoding]::new($false))
