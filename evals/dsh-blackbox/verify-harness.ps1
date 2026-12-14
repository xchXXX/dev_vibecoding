#Requires -Version 5.1
<#
.SYNOPSIS
  核对测试用的 DSH 安装与当前仓库是否一致，输出 harness 指纹。

.DESCRIPTION
  对比安装后的 AGENTS.md（harness 标记块）、harness/、skills/ 与仓库 core/、skills/ 和 install.py 生成的入口块。
  全部一致：输出 harness 指纹（安装时间 + 文件数 + 文件哈希摘要），退出 0。
  不一致：列出差异，退出 1；不一致不得开始 AI 行为黑盒测试。

.PARAMETER Target
  安装目录；默认 DSH_HOME 或 %USERPROFILE%\.dsh。

.PARAMETER RepoRoot
  harness 仓库根；默认本脚本往上两级。

.PARAMETER Python
  仓库侧 Python 解释器；默认 PYTHON 环境变量，再依次试 python、python3、py。

.PARAMETER Reinstall
  先调用仓库 install.py 重新安装到 Target（安装器会先备份），再核对。

.PARAMETER JsonOut
  可选：把结论和指纹写成 JSON 文件。

.EXAMPLE
  .\verify-harness.ps1 -Target $env:USERPROFILE\.dsh
.EXAMPLE
  .\verify-harness.ps1 -Target ..\..\.tmp\run-a1b2\dsh-install -Reinstall -JsonOut ..\..\.tmp\run-a1b2\harness.json
#>
[CmdletBinding()]
param(
    [string]$Target = $env:DSH_HOME,
    [string]$RepoRoot = $env:HARNESS_REPO,
    [string]$Python = $env:PYTHON,
    [switch]$Reinstall,
    [string]$JsonOut
)

$ErrorActionPreference = 'Stop'

if (-not $Target) { $Target = Join-Path $env:USERPROFILE '.dsh' }
if (-not $RepoRoot) { $RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path }
if (-not (Test-Path -LiteralPath $Target -PathType Container)) { throw "安装目录不存在：$Target" }
$Target = (Resolve-Path -LiteralPath $Target).Path
$RepoRoot = (Resolve-Path -LiteralPath $RepoRoot).Path

function Resolve-PythonPath {
    if ($Python) {
        $cmd = Get-Command $Python -ErrorAction SilentlyContinue
        if (-not $cmd) { throw "找不到指定的 Python：$Python" }
        return $cmd.Source
    }
    foreach ($name in @('python', 'python3', 'py')) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    throw '找不到 python；请用 -Python 指定解释器路径'
}
$Python = Resolve-PythonPath
$installPy = Join-Path $RepoRoot 'install.py'
if (-not (Test-Path -LiteralPath $installPy)) { throw "仓库里没有 install.py：$installPy" }

$oldConsole = [Console]::OutputEncoding
$oldUtf8 = $env:PYTHONUTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONUTF8 = '1'
try {
    if ($Reinstall) {
        Write-Host "重新安装：$Python -X utf8 $installPy install --platform dsh --target $Target --force"
        & $Python -X utf8 $installPy install --platform dsh --target $Target --force
        if ($LASTEXITCODE -ne 0) { throw "重新安装失败，退出码 $LASTEXITCODE" }
    }

    function Get-RelHashes([string]$Root, [string[]]$Skip) {
        $map = @{}
        if (-not (Test-Path -LiteralPath $Root)) { return $map }
        $prefixLen = $Root.Length + 1
        foreach ($f in Get-ChildItem -LiteralPath $Root -Recurse -File -Force) {
            $rel = $f.FullName.Substring($prefixLen).Replace('\', '/')
            $skipIt = $false
            foreach ($s in $Skip) { if ($rel -match $s) { $skipIt = $true; break } }
            if ($skipIt) { continue }
            $map[$rel] = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLower()
        }
        return $map
    }

    function Compare-Maps([string]$Name, $Expected, $Actual) {
        $out = New-Object System.Collections.Generic.List[string]
        foreach ($k in $Expected.Keys) {
            if (-not $Actual.ContainsKey($k)) { $out.Add("缺少 $Name/$k") }
            elseif ($Actual[$k] -ne $Expected[$k]) { $out.Add("内容不同 $Name/$k") }
        }
        foreach ($k in $Actual.Keys) {
            if (-not $Expected.ContainsKey($k)) { $out.Add("多出 $Name/$k（安装里有、仓库里没有）") }
        }
        return $out
    }

    $cacheSkip = @('(^|/)__pycache__/', '\.pyc$')
    $skillSkip = @('(^|/)__pycache__/', '\.pyc$', '(^|/)tests/', '(^|/)\.harness-managed$')

    $diffs = @()
    $diffs += @(Compare-Maps 'harness' `
                (Get-RelHashes (Join-Path $RepoRoot 'core') $cacheSkip) `
                (Get-RelHashes (Join-Path $Target 'harness') $cacheSkip))

    foreach ($skill in Get-ChildItem -LiteralPath (Join-Path $RepoRoot 'skills') -Directory) {
        $name = $skill.Name
        $diffs += @(Compare-Maps "skills/$name" `
                    (Get-RelHashes $skill.FullName $skillSkip) `
                    (Get-RelHashes (Join-Path $Target "skills/$name") $skillSkip))
    }

    $entryPath = Join-Path $Target 'AGENTS.md'
    if (-not (Test-Path -LiteralPath $entryPath)) {
        $diffs += '缺少 AGENTS.md'
    }
    else {
        $entry = Get-Content -LiteralPath $entryPath -Raw -Encoding utf8
        $begin = '<!-- harness-v2:begin -->'
        $end = '<!-- harness-v2:end -->'
        $beginCount = ([regex]::Matches($entry, [regex]::Escape($begin))).Count
        $endCount = ([regex]::Matches($entry, [regex]::Escape($end))).Count
        $block = [regex]::Match($entry, '(?s)' + [regex]::Escape($begin) + '.*?' + [regex]::Escape($end))
        if ($beginCount -ne 1 -or $endCount -ne 1 -or -not $block.Success) {
            $diffs += 'AGENTS.md 的 harness 标记块不完整（开始/结束标记应各出现一次）'
        }
        elseif ($entry.Contains('<HARNESS_ROOT>')) {
            $diffs += 'AGENTS.md 里还留着未替换的 <HARNESS_ROOT>'
        }
        else {
            $oldRepo = $env:DSH_VERIFY_REPO
            $oldHarness = $env:DSH_VERIFY_HARNESS
            try {
                $env:DSH_VERIFY_REPO = $RepoRoot
                $env:DSH_VERIFY_HARNESS = (Join-Path $Target 'harness')
                $code = 'import os, sys; sys.path.insert(0, os.environ["DSH_VERIFY_REPO"]); import install; from pathlib import Path; print(install.entry_block("dsh", Path(os.environ["DSH_VERIFY_HARNESS"])), end="")'
                $expected = (((& $Python -X utf8 -c $code) -join "`n") -replace "`r`n", "`n").Trim()
            }
            finally {
                if ($null -eq $oldRepo) { Remove-Item Env:DSH_VERIFY_REPO -ErrorAction SilentlyContinue } else { $env:DSH_VERIFY_REPO = $oldRepo }
                if ($null -eq $oldHarness) { Remove-Item Env:DSH_VERIFY_HARNESS -ErrorAction SilentlyContinue } else { $env:DSH_VERIFY_HARNESS = $oldHarness }
            }
            if ($expected -ne (($block.Value -replace "`r`n", "`n").Trim())) {
                $diffs += 'AGENTS.md 的 harness 标记块与仓库生成的入口块不一致'
            }
        }
    }

    $fingerprintFiles = @()
    $fingerprintFiles += @(Get-ChildItem -LiteralPath (Join-Path $Target 'harness') -Recurse -File -Force -ErrorAction SilentlyContinue)
    $fingerprintFiles += @(Get-ChildItem -LiteralPath (Join-Path $Target 'skills') -Recurse -File -Force -ErrorAction SilentlyContinue)
    if (Test-Path -LiteralPath $entryPath) { $fingerprintFiles += Get-Item -LiteralPath $entryPath }
    $lines = foreach ($f in $fingerprintFiles) {
        $rel = $f.FullName.Substring($Target.Length + 1).Replace('\', '/')
        $hash = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLower()
        "${rel}:$hash"
    }
    $joined = ($lines | Sort-Object) -join "`n"
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $digest = ($sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($joined)) | ForEach-Object { $_.ToString('x2') }) -join ''
    $installedAt = ($fingerprintFiles | Measure-Object -Property LastWriteTime -Maximum).Maximum
    $result = [ordered]@{
        target       = $Target
        repo         = $RepoRoot
        consistent   = ($diffs.Count -eq 0)
        differences  = @($diffs)
        fingerprint  = $digest
        file_count   = $fingerprintFiles.Count
        installed_at = if ($installedAt) { $installedAt.ToString('yyyy-MM-dd HH:mm:ss') } else { '' }
    }
}
finally {
    if ($null -eq $oldUtf8) { Remove-Item Env:PYTHONUTF8 -ErrorAction SilentlyContinue } else { $env:PYTHONUTF8 = $oldUtf8 }
    [Console]::OutputEncoding = $oldConsole
}

if ($JsonOut) {
    $jsonDir = Split-Path -Parent $JsonOut
    if ($jsonDir -and -not (Test-Path -LiteralPath $jsonDir)) { New-Item -ItemType Directory -Force -Path $jsonDir | Out-Null }
    $result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $JsonOut -Encoding utf8
}

if (-not $result.consistent) {
    Write-Host "安装与仓库不一致（$($result.differences.Count) 处；不一致不得开测）："
    $result.differences | Select-Object -First 30 | ForEach-Object { Write-Host "  - $_" }
    if ($result.differences.Count -gt 30) { Write-Host "  ……还有 $($result.differences.Count - 30) 处" }
    exit 1
}

Write-Host "安装与仓库一致：$Target"
Write-Host "harness 指纹：$($result.fingerprint.Substring(0, 16))（完整值见下）"
Write-Host "  完整哈希：$($result.fingerprint)"
Write-Host "  文件数：$($result.file_count)"
Write-Host "  安装时间：$($result.installed_at)"
exit 0
