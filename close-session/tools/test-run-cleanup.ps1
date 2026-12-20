# test-run-cleanup.ps1 | Windows fixture for run-cleanup.ps1 | v1.2 2026-12-20
# Builds a throwaway git repository under -Work (which must not exist yet), runs run-cleanup.ps1
# ten times (the eighth and ninth under code page 65001, the ninth and tenth on a non-ASCII file name) and checks
# each summary line and which files survive. Every guarded file holds
# content whose blob is in git, so only the guard under test can keep it. Prints one CHECK line per
# assertion and ends with FIXTURE PASS or FIXTURE FAIL. Writes nothing outside -Work.
param([Parameter(Mandatory = $true)][string]$Work)
$ErrorActionPreference = 'Stop'
$tool = Join-Path $PSScriptRoot 'run-cleanup.ps1'
if (($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Work) + '|' + $tool) -match '%') { 'STOP: the -Work path and the script folder must not contain %'; 'FIXTURE FAIL'; exit 1 }
$cp = [string]((cmd /c chcp) -replace '\D', '')
if (Test-Path -LiteralPath $Work) { "STOP: $Work already exists"; 'FIXTURE FAIL'; exit 1 }
$utf8 = New-Object System.Text.UTF8Encoding $false
$null = New-Item -ItemType Directory -Path $Work
$Work = (Resolve-Path -LiteralPath $Work).Path
$repo = Join-Path $Work 'repo'
$null = New-Item -ItemType Directory -Path $repo
$held = "held text`n"
function Put([string]$rel, [string]$text) {
    $p = Join-Path $repo $rel
    $dir = Split-Path -Parent $p
    if (-not (Test-Path -LiteralPath $dir)) { $null = New-Item -ItemType Directory -Path $dir -Force }
    [IO.File]::WriteAllText($p, $text, $utf8)
}
function Md5([string]$rel) {
    $b = [IO.File]::ReadAllBytes((Join-Path $repo $rel))
    [BitConverter]::ToString([Security.Cryptography.MD5]::Create().ComputeHash($b)).Replace('-', '').ToLower()
}
function There([string]$rel) { return (Test-Path -LiteralPath (Join-Path $repo $rel)) }
Put 'keep.md' $held
Put 'final.md' "final text`n"
Set-Location -LiteralPath $repo
$ErrorActionPreference = 'Continue'
git init -q 2>$null
git -c core.autocrlf=false add keep.md final.md 2>$null
git -c user.name=fixture -c user.email=fixture@example.invalid -c commit.gpgsign=false commit -q -m fixture 2>$null
$ErrorActionPreference = 'Stop'
Put 'keep.md.bak' $held
Put 'changed.md.bak' "text no commit holds`n"
Put 'backups\retired-old\keep.md.bak' $held
Put '.claude\keep.md.bak' $held
Put 'prepared\cand\final.v2.md' "draft`n"
Put 'prepared\cand\other.v3.md' "draft`n"
Put 'prepared\cand\bad.v2.md' "draft`n"
Put 'prepared\solo\only.v2.md' "draft`n"
Put 'prepared\cleanup.md' $held
Put 'tools\__pycache__\x.pyc' "cache`n"
$fin = Md5 'final.md'
$keepMd5 = Md5 'keep.md'
$hdr = "class`tpath`tevidence"
function Plan([string]$name, [string[]]$rows) {
    $p = Join-Path $Work $name
    [IO.File]::WriteAllLines($p, (@($hdr) + $rows), $utf8)
    return $p
}
$pass = 0; $fail = 0
function Check([string]$name, [bool]$ok) {
    if ($ok) { $script:pass++; "CHECK PASS $name" } else { $script:fail++; "CHECK FAIL $name" }
}
function Last([string]$root, [string]$plan) {
    $out = @(& powershell -NoProfile -ExecutionPolicy Bypass -File $tool -Root $root -Plan $plan -PruneUnder 'prepared')
    return [string]$out[-1]
}
$plan1 = Plan 'plan1.tsv' @(
    "git-held`tkeep.md.bak`t",
    "git-held`tchanged.md.bak`t",
    "git-held`tbackups\retired-old\keep.md.bak`t",
    "superseded`tprepared\cand\final.v2.md`tmd5 $fin dest final.md",
    "superseded`tprepared\cand\other.v3.md`tmd5 00000000000000000000000000000000 dest final.md",
    "git-held`tprepared\cleanup.md`t",
    "cache`ttools\__pycache__`t",
    "git-held`tnever-existed.md.bak`t",
    "git-held`t.claude/keep.md.bak`t",
    "git-held`tkeep.md`t",
    "superseded`tprepared\solo\only.v2.md`tmd5 $fin dest final.md",
    "superseded`tprepared\cand\bad.v2.md`tmd5 $fin dest <notes-root>\x",
    "git-held`tkeep.md.bak:stream`t"
)
$r = Last $repo $plan1
"run 1: $r"
Check 'run 1 counts and PASS' ($r -eq 'listed 13 removed 4 skipped 8 absent 1 remaining 0 empty_folders 1 PASS')
Check 'git-held copy removed' (-not (There 'keep.md.bak'))
Check 'copy no commit holds kept' (There 'changed.md.bak')
Check 'retired-* kept' (There 'backups\retired-old\keep.md.bak')
Check '.claude row with a forward slash kept' (There '.claude\keep.md.bak')
Check 'tracked file kept' ((There 'keep.md') -and ((Md5 'keep.md') -eq $keepMd5))
Check 'superseded with matching md5 removed' (-not (There 'prepared\cand\final.v2.md'))
Check 'superseded with wrong md5 kept' (There 'prepared\cand\other.v3.md')
Check 'bad destination path kept' (There 'prepared\cand\bad.v2.md')
Check 'cleanup.md kept' (There 'prepared\cleanup.md')
Check 'cache folder removed' (-not (There 'tools\__pycache__'))
Check 'emptied candidate folder pruned' (-not (There 'prepared\solo'))
Check 'prepared folder itself kept' (There 'prepared')
$plan2 = Plan 'plan2.tsv' @("git-held`tkeep.md.bak`t", "superseded`tprepared\cand\final.v2.md`tmd5 $fin dest final.md", "cache`ttools\__pycache__`t")
$r = Last $repo $plan2
"run 2: $r"
Check 'all-absent run prints ABSENT' ($r -eq 'listed 3 removed 0 skipped 0 absent 3 remaining 0 empty_folders 0 ABSENT')
$plan3 = Plan 'plan3.tsv' @("duplicate`tprepared\cleanup.md`tmd5 $keepMd5 twin keep.md")
$r = Last $repo $plan3
"run 3: $r"
Check 'cleanup.md with a valid twin kept, NOOP' (($r -eq 'listed 1 removed 0 skipped 1 absent 0 remaining 0 empty_folders 0 NOOP') -and (There 'prepared\cleanup.md'))
$plan4 = Plan 'plan4.tsv' @("superseded`tfinal.md`tmd5 $fin dest final.md")
$r = Last $repo $plan4
"run 4: $r"
Check 'file named as its own destination kept' (($r -eq 'listed 1 removed 0 skipped 1 absent 0 remaining 0 empty_folders 0 NOOP') -and (There 'final.md'))
Put 'prepared\copy-of-keep.md' $held
$plan5 = Plan 'plan5.tsv' @("duplicate`tprepared\copy-of-keep.md`tmd5 $keepMd5 twin keep.md")
$r = Last $repo $plan5
"run 5: $r"
Check 'duplicate with a real twin removed' (($r -eq 'listed 1 removed 1 skipped 0 absent 0 remaining 0 empty_folders 0 PASS') -and (There 'keep.md'))
$r = Last $repo (Join-Path $Work 'no-such-plan.tsv')
"run 6: $r"
Check 'missing plan prints FAIL' ($r -eq 'FAIL')
$plan7 = Plan 'plan7.tsv' @("git-held`tkeep.md.bak`t")
$r = Last (Join-Path $repo 'backups\retired-old') $plan7
"run 7: $r"
Check 'root inside retired-* stops with FAIL' (($r -eq 'FAIL') -and (There 'backups\retired-old\keep.md.bak'))
Put 'keep.md.bak' $held
$plan8 = Plan 'plan8.tsv' @("git-held`tkeep.md.bak`t")
$r = ''
try { $r = [string]@(cmd /c "chcp 65001 >nul & powershell -NoProfile -ExecutionPolicy Bypass -File `"$tool`" -Root `"$repo`" -Plan `"$plan8`"")[-1] } finally { if ($cp) { $null = cmd /c "chcp $cp" } }
"run 8: $r"
Check 'git-held removed under code page 65001' (($r -eq 'listed 1 removed 1 skipped 0 absent 0 remaining 0 empty_folders 0 PASS') -and -not (There 'keep.md.bak'))
# runs 9 and 10: git hash-object reads the path from stdin, so a wrong byte encoding of a non-ASCII name makes git fail to open
# the file and the run stops with FAIL; removal proves git received the name as UTF-8. The name is built from code points
# because Windows PowerShell 5.1 reads a BOM-less script as ANSI.
$wide = 'prepared\caf' + [char]0x00E9 + '-' + [char]0x4E2D + '.md.bak'
Put $wide $held
$plan9 = Plan 'plan9.tsv' @("git-held`t$wide`t")
$r = ''
try { $r = [string]@(cmd /c "chcp 65001 >nul & powershell -NoProfile -ExecutionPolicy Bypass -File `"$tool`" -Root `"$repo`" -Plan `"$plan9`"")[-1] } finally { if ($cp) { $null = cmd /c "chcp $cp" } }
"run 9: $r"
Check 'non-ASCII git-held name removed under code page 65001' (($r -eq 'listed 1 removed 1 skipped 0 absent 0 remaining 0 empty_folders 0 PASS') -and -not (There $wide))
Put $wide $held
$r = Last $repo $plan9
"run 10: $r"
Check "non-ASCII git-held name removed under the session code page ($cp)" (($r -eq 'listed 1 removed 1 skipped 0 absent 0 remaining 0 empty_folders 0 PASS') -and -not (There $wide))
"checks passed $pass failed $fail"
if ($fail -eq 0) { 'FIXTURE PASS' } else { 'FIXTURE FAIL' }
