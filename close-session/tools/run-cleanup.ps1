# run-cleanup.ps1 | close-session Cleanup sweep deletion command | v1.1 2026-12-19 (UTF-8 console: stdin without BOM, console encoding restored on exit)
# Deletes only the paths a plan TSV lists (relative to -Root), and only after each passes its class check:
#   git-held    a non-empty, untracked file whose blob id (git hash-object) appears in
#               git rev-list --objects --all of -Root
#   superseded  evidence "md5 <32 hex> dest <path>": the destination (relative to -Root, or absolute),
#               not itself listed, still exists with that md5
#   duplicate   evidence "md5 <32 hex> twin <path>": the file still has that md5 and its twin, not
#               itself listed, still exists with the same md5
#   cache       a folder named __pycache__, .pytest_cache or .pytest-tmp holding no reparse point
# Stops before deleting when -Root or -Plan cannot be resolved, -Root or a folder above it is a
# reparse point, -Root is not the top of a git work tree (git-held rows only), a git call fails, or
# -Root lies under .git, .claude, backups\retired-* or backups\copy-scripts-archive. Every row
# check fails closed: a row is deleted only when its class check sets it clear. Skipped whatever the
# plan says: rows starting with a slash; names holding ~ and a digit (8.3 short names), $, a
# backtick, a colon, a control character or ".."; a name part ending in a dot or space; paths that
# resolve outside -Root or to it; any file named cleanup.md; anything under .git, .claude,
# backups\retired-* or backups\copy-scripts-archive (tested on the resolved path); paths of 240
# characters or more; paths through a reparse point; files inside a listed cache folder; a
# non-cache row that is not a file; and a destination or twin that is listed or lies inside a
# listed cache folder. A cache folder is removed by a walk that never follows a reparse point.
# Removes folders left empty only under the -PruneUnder prefixes (relative to -Root).
# Appends to one log beside the plan (<plan name>.log), with a header per run, and prints listed, removed, skipped, absent,
# remaining, empty_folders and a result: FAIL when the plan has no rows or the counts do not
# reconcile or the log cannot be written, ABSENT when every listed path was already gone, NOOP
# when nothing was removed and not every row was absent, otherwise PASS (listed equals removed plus skipped plus
# absent and remaining is 0).
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [Parameter(Mandatory = $true)][string]$Plan,
    [string[]]$PruneUnder = @()
)
$ErrorActionPreference = 'Continue'
$protected = '(^|\\)(\.git|\.claude)(\\|$)|(^|\\)backups\\(retired-[^\\]*|copy-scripts-archive)(\\|$)'
try {
    $Root = (Resolve-Path -LiteralPath $Root -ErrorAction Stop).Path.TrimEnd('\')
    $Plan = (Resolve-Path -LiteralPath $Plan -ErrorAction Stop).Path
} catch { 'STOP: -Root or -Plan not found; nothing deleted'; 'FAIL'; exit 1 }
if ($Root -match $protected) { 'STOP: -Root lies in a protected folder; nothing deleted'; 'FAIL'; exit 1 }
$chain = $Root
while ($chain) {
    $ci = Get-Item -LiteralPath $chain -Force -ErrorAction SilentlyContinue
    if ($ci -and (($ci.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0)) { 'STOP: -Root or a folder above it is a reparse point; nothing deleted'; 'FAIL'; exit 1 }
    $up = Split-Path -Parent $chain
    if ($up -eq $chain) { break }
    $chain = $up
}
$utf8 = New-Object System.Text.UTF8Encoding $false
$OutputEncoding = $utf8
$oldOut = [Console]::OutputEncoding
[Console]::OutputEncoding = $utf8
try {
$cacheNames = @('__pycache__', '.pytest_cache', '.pytest-tmp')
Set-Location -LiteralPath $Root

$lines = @(Get-Content -LiteralPath $Plan -Encoding UTF8 | Where-Object { $_ -ne '' })
if ($lines.Count -gt 0 -and $lines[0].Split("`t")[0] -eq 'class') { $lines = @($lines | Select-Object -Skip 1) }
$items = @($lines | ForEach-Object {
    $c = $_.Split("`t")
    [pscustomobject]@{ Class = $c[0]; Rel = $(if ($c.Count -gt 1) { $c[1] } else { '' }); Ev = $(if ($c.Count -gt 2) { $c[2] } else { '' }) } })
if ($items.Count -eq 0) { 'STOP: the plan has no rows; nothing deleted'; 'FAIL'; exit 1 }

function Get-Full([string]$p) {
    try {
        if ([IO.Path]::IsPathRooted($p)) { return [IO.Path]::GetFullPath($p) }
        return [IO.Path]::GetFullPath((Join-Path $Root $p))
    } catch { return $null }
}
$planSet = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
foreach ($it in $items) { $f = Get-Full $it.Rel; if ($f) { [void]$planSet.Add($f) } }
$cacheFull = @($items | Where-Object { $_.Class -eq 'cache' } | ForEach-Object { Get-Full $_.Rel } | Where-Object { $_ } | ForEach-Object { $_ + '\' })
$md5alg = [Security.Cryptography.MD5]::Create()
$md5Cache = @{}
function Get-Md5([string]$p) {
    try {
        $fs = [IO.File]::OpenRead($p)
        try { return [BitConverter]::ToString($md5alg.ComputeHash($fs)).Replace('-', '').ToLower() } finally { $fs.Dispose() }
    } catch { return 'ERR' }
}
function Test-InListedCache([string]$p) {
    foreach ($c in $cacheFull) { if ($p.StartsWith($c, [StringComparison]::OrdinalIgnoreCase)) { return $true } }
    return $false
}
function Test-Reparse([string]$p) {
    $d = $p
    while ($d -and $d.Length -gt $Root.Length) {
        $i = Get-Item -LiteralPath $d -Force -ErrorAction SilentlyContinue
        if ($i -and (($i.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0)) { return $true }
        $d = Split-Path -Parent $d
    }
    return $false
}
function Test-BadName([string]$rel) {
    if ([string]::IsNullOrWhiteSpace($rel) -or $rel -match '^[\\/]' -or $rel -match '~\d') { return 'name' }
    if ($rel -match '[\$`:]' -or $rel -match '[\x00-\x1f]' -or $rel -match '\.\.' -or $rel -match '[ .]([\\/]|$)') { return 'name' }
    $n = Get-Full $rel
    if (-not $n -or -not $n.StartsWith($Root + '\', [StringComparison]::OrdinalIgnoreCase)) { return 'name' }
    if ($n.Length -ge 240) { return 'long path' }
    $r2 = $n.Substring($Root.Length + 1)
    if ((Split-Path -Leaf $r2) -eq 'cleanup.md') { return 'cleanup.md' }
    if ($r2 -match $protected) { return 'protected' }
    return $null
}
function Remove-CacheTree([string]$dir) {
    # walks one level at a time, never follows a reparse point, removes folders only when empty
    foreach ($e in @(Get-ChildItem -LiteralPath $dir -Force -ErrorAction Stop)) {
        if (($e.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw "reparse point at $($e.FullName)" }
        if ($e.PSIsContainer) { Remove-CacheTree $e.FullName } else { Remove-Item -LiteralPath $e.FullName -Force -ErrorAction Stop }
    }
    [IO.Directory]::Delete($dir, $false)
}
function Get-Presence([string]$full) {
    # 'present', 'absent' or 'unreadable'; absent only when the parent is gone or lists no such entry
    if (Test-Path -LiteralPath $full) { return 'present' }
    $parent = Split-Path -Parent $full
    if (-not [IO.Directory]::Exists($parent)) { return 'absent' }
    try {
        $leaf = Split-Path -Leaf $full
        foreach ($e in [IO.Directory]::GetFileSystemEntries($parent)) {
            if ([string]::Equals((Split-Path -Leaf $e), $leaf, [StringComparison]::OrdinalIgnoreCase)) { return 'unreadable' }
        }
        return 'absent'
    } catch { return 'unreadable' }
}

$blobOf = @{}
$inGit = New-Object 'System.Collections.Generic.HashSet[string]'
$tracked = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
$gh = @($items | Where-Object { $_.Class -eq 'git-held' -and -not (Test-BadName $_.Rel) -and (Test-Path -LiteralPath (Get-Full $_.Rel) -PathType Leaf) })
if ($gh.Count -gt 0) {
    $top = (git rev-parse --show-toplevel 2>$null)
    if ($LASTEXITCODE -ne 0 -or -not $top -or [IO.Path]::GetFullPath($top) -ne $Root) { 'STOP: -Root is not the top of a git work tree; nothing deleted'; 'FAIL'; exit 1 }
    git rev-list --objects --all --no-object-names 2>$null | ForEach-Object { if ($_.Length -ge 40) { [void]$inGit.Add($_.Substring(0, 40)) } }
    if ($LASTEXITCODE -ne 0) { 'STOP: git rev-list failed; nothing deleted'; 'FAIL'; exit 1 }
    if ($inGit.Count -eq 0) { 'STOP: git rev-list returned nothing under {0}; nothing deleted' -f $Root; 'FAIL'; exit 1 }
    $ls = (git -c core.quotepath=off ls-files -z 2>$null) -join ''
    if ($LASTEXITCODE -ne 0) { 'STOP: git ls-files failed; nothing deleted'; 'FAIL'; exit 1 }
    foreach ($t in $ls.Split([char]0)) { if ($t) { [void]$tracked.Add($t) } }
    $relOf = @($gh | ForEach-Object { (Get-Full $_.Rel).Substring($Root.Length + 1).Replace('\', '/') })
    # Windows PowerShell 5.1 writes native stdin with [Console]::InputEncoding, which under code page 65001 emits a BOM
    $inEnc = [Console]::InputEncoding
    try { [Console]::InputEncoding = $utf8 } catch { }
    try { $blobs = @($relOf | git -c core.quotepath=off hash-object --stdin-paths 2>$null) } finally { try { [Console]::InputEncoding = $inEnc } catch { } }
    if ($blobs.Count -ne $gh.Count) { 'STOP: {0} blob ids for {1} files; nothing deleted' -f $blobs.Count, $gh.Count; 'FAIL'; exit 1 }
    for ($i = 0; $i -lt $gh.Count; $i++) { $blobOf[$gh[$i].Rel] = @($blobs[$i], $relOf[$i]) }
}

$log = New-Object 'System.Collections.Generic.List[string]'
$parents = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
$status = @{}
$removed = 0; $skipped = 0; $absent = 0; $folders = 0
for ($k = 0; $k -lt $items.Count; $k++) {
    $it = $items[$k]
    $why = Test-BadName $it.Rel
    $full = $null
    if (-not $why) {
        $full = Get-Full $it.Rel
        $pres = Get-Presence $full
        if ($pres -eq 'absent') { $absent++; $status[$k] = 'ABSENT'; $log.Add("ABSENT`t$($it.Rel)"); continue }
        if ($pres -eq 'unreadable') { $why = 'unreadable' }
    }
    if (-not $why) {
        $why = 'unchecked'
        try {
            if (Test-Reparse $full) { $why = 'reparse point' }
            elseif ($it.Class -ne 'cache' -and (Test-InListedCache $full)) { $why = 'inside a listed cache' }
            elseif ($it.Class -ne 'cache' -and -not (Test-Path -LiteralPath $full -PathType Leaf)) { $why = 'not a file' }
            elseif ($it.Class -eq 'git-held') {
                $b = $blobOf[$it.Rel]
                if (-not $b) { $why = 'blob not computed' }
                elseif ((Get-Item -LiteralPath $full -Force).Length -eq 0) { $why = 'empty file' }
                elseif ($tracked.Contains($b[1])) { $why = 'tracked' }
                elseif (-not $inGit.Contains($b[0])) { $why = 'blob not in git' }
                else { $why = $null }
            }
            elseif ($it.Class -eq 'cache') {
                $leaf = Split-Path -Leaf $full
                if ($cacheNames -notcontains $leaf -or -not (Test-Path -LiteralPath $full -PathType Container)) { $why = 'not a cache folder' }
                elseif (@(Get-ChildItem -LiteralPath $full -Recurse -Force -Attributes ReparsePoint -ErrorAction Stop).Count -gt 0) { $why = 'reparse point inside' }
                else { $why = $null }
            }
            elseif ($it.Class -eq 'superseded' -or $it.Class -eq 'duplicate') {
                $kw = $(if ($it.Class -eq 'superseded') { 'dest' } else { 'twin' })
                if ($it.Ev -notmatch "^md5 ([0-9a-f]{32}) $kw (.+)$") { $why = 'bad evidence' }
                else {
                    $want = $Matches[1]; $other = $(if ($Matches[2] -match '~\d') { $null } else { Get-Full $Matches[2] })
                    if (-not $other) { $why = 'bad evidence path' }
                    elseif ($planSet.Contains($other) -or (Test-InListedCache $other)) { $why = "$kw is listed" }
                    elseif (-not (Test-Path -LiteralPath $other -PathType Leaf) -or (Test-Reparse $other)) { $why = "$kw unreadable" }
                    elseif ($it.Class -eq 'duplicate' -and (Get-Md5 $full) -ne $want) { $why = 'md5 changed' }
                    else {
                        if (-not $md5Cache.ContainsKey($other)) { $md5Cache[$other] = Get-Md5 $other }
                        if ($md5Cache[$other] -ne $want) { $why = "$kw md5 differs" } else { $why = $null }
                    }
                }
            }
            else { $why = 'unknown class' }
        } catch { $why = 'check error' }
    }
    if ($why) { $skipped++; $status[$k] = 'SKIP'; $log.Add("SKIP $why`t$($it.Rel)"); continue }
    try {
        if ($it.Class -eq 'cache') { Remove-CacheTree $full }
        else { Remove-Item -LiteralPath $full -Force -ErrorAction Stop }
        $removed++; $status[$k] = 'REMOVED'
        $log.Add("REMOVED $($it.Class) $(if ($blobOf[$it.Rel]) { $blobOf[$it.Rel][0] })`t$($it.Rel)")
        [void]$parents.Add((Split-Path -Parent $full))
    } catch { $status[$k] = 'ERROR'; $log.Add("ERROR $($_.Exception.Message)`t$($it.Rel)") }
}

foreach ($p in @($parents)) {
    $d = $p
    while ($d.Length -gt $Root.Length + 1) {
        $rel = $d.Substring($Root.Length + 1) + '\'
        $ok = $false
        foreach ($r in $PruneUnder) {
            $pre = $r.TrimEnd('\') + '\'
            if ($rel.StartsWith($pre, [StringComparison]::OrdinalIgnoreCase) -and $rel.Length -gt $pre.Length) { $ok = $true }
        }
        if (-not $ok) { break }
        if (-not (Test-Path -LiteralPath $d)) { $d = Split-Path -Parent $d; continue }
        if (@(Get-ChildItem -LiteralPath $d -Force).Count -gt 0) { break }
        try { [IO.Directory]::Delete($d, $false); $folders++; $log.Add("REMOVED empty folder`t$rel") } catch { break }
        $d = Split-Path -Parent $d
    }
}

$remaining = 0
for ($k = 0; $k -lt $items.Count; $k++) {
    if ($status[$k] -eq 'REMOVED' -or $status[$k] -eq 'ERROR') {
        $f = Get-Full $items[$k].Rel
        if ($f -and (Test-Path -LiteralPath $f)) { $remaining++ }
    }
}
$logPath = $Plan + '.log'
$logOk = $true
try {
    $head = @('', ('# run {0} | plan {1}' -f (Get-Date -Format 'yyyy-MM-ddTHH:mm:ss'), $Plan))
    [IO.File]::AppendAllText($logPath, ((@($head) + @($log)) -join "`r`n") + "`r`n", $utf8)
} catch { $logOk = $false; "log write failed: $($_.Exception.Message)" }
$log | Where-Object { $_ -like 'SKIP*' -or $_ -like 'ERROR*' } | Select-Object -First 5
"log $logPath"
$res = 'FAIL'
if ($logOk -and $items.Count -eq ($removed + $skipped + $absent) -and $remaining -eq 0) {
    if ($absent -eq $items.Count) { $res = 'ABSENT' }
    elseif ($removed -eq 0) { $res = 'NOOP' }
    else { $res = 'PASS' }
}
'listed {0} removed {1} skipped {2} absent {3} remaining {4} empty_folders {5} {6}' -f $items.Count, $removed, $skipped, $absent, $remaining, $folders, $res
} finally { try { [Console]::OutputEncoding = $oldOut } catch { } }
