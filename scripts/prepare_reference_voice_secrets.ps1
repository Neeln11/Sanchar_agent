param(
    [string]$WavPath = "D:\GTA 6\assets\reference_voice_hi.wav",
    [int]$MaxChunkChars = 45000,
    [int]$CopyChunk = 0,
    [switch]$VerifyOnly
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $WavPath)) {
    throw "Reference WAV not found: $WavPath"
}

$ExpectedSha256 = "e1bf7a4e58fc86b3fe2ef6150c049543aa48bcaee9f31a3ac71f94dec4f003be"
$bytes = [System.IO.File]::ReadAllBytes($WavPath)
$shaObj = [System.Security.Cryptography.SHA256]::Create()
$hashBytes = $shaObj.ComputeHash($bytes)
$actualSha256 = ([System.BitConverter]::ToString($hashBytes) -replace "-", "").ToLowerInvariant()

if ($actualSha256 -ne $ExpectedSha256) {
    throw "SHA-256 mismatch! Expected $ExpectedSha256, got $actualSha256"
}

$b64 = [System.Convert]::ToBase64String($bytes)
$totalLen = $b64.Length
$chunkCount = [int][Math]::Ceiling($totalLen / [double]$MaxChunkChars)

Write-Host "=== Reference Voice Secret Preparation ==="
Write-Host "File Bytes     : $($bytes.Length)"
Write-Host "SHA-256        : $actualSha256 (MATCHED)"
Write-Host "Base64 Length  : $totalLen chars"
Write-Host "Max Chunk Size : $MaxChunkChars chars"
Write-Host "Chunk Count    : $chunkCount"
Write-Host ""

$chunks = @()
for ($i = 0; $i -lt $chunkCount; $i++) {
    $start = $i * $MaxChunkChars
    $len = [Math]::Min($MaxChunkChars, $totalLen - $start)
    $part = $b64.Substring($start, $len)
    $name = "TFE_REFERENCE_VOICE_B64_{0:D2}" -f ($i + 1)
    $chunks += [PSCustomObject]@{ Index = ($i + 1); Name = $name; Length = $len; Value = $part }
    Write-Host ("  {0} : {1} chars (<= 48 KB limit: {2})" -f $name, $len, ($len -le 48000))
}

# Round-trip in-memory verification without printing secrets
$rejoined = ($chunks | ForEach-Object { $_.Value }) -join ""
$decoded = [System.Convert]::FromBase64String($rejoined)
$reHash = ([System.BitConverter]::ToString($shaObj.ComputeHash($decoded)) -replace "-", "").ToLowerInvariant()
if ($reHash -ne $ExpectedSha256) {
    throw "In-memory chunk round-trip SHA-256 verification failed!"
}
Write-Host "`nIn-Memory Round-Trip Status: PASSED (SHA-256 verified, 0 secret values printed or written)"

if ($VerifyOnly) {
    exit 0
}

if ($CopyChunk -gt 0) {
    if ($CopyChunk -gt $chunkCount) {
        throw "CopyChunk $CopyChunk out of range (1..$chunkCount)"
    }
    $sel = $chunks[$CopyChunk - 1]
    Set-Clipboard -Value $sel.Value
    Write-Host "`nCopied $($sel.Name) ($($sel.Length) chars) to Windows clipboard."
    exit 0
}

Write-Host "`nTo copy a chunk to your clipboard without printing it, run:"
Write-Host "  powershell -ExecutionPolicy Bypass -File scripts\prepare_reference_voice_secrets.ps1 -CopyChunk 1"
Write-Host "  (Repeat -CopyChunk 2 through $chunkCount)"
