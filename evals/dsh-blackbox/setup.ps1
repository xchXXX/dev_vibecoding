#Requires -Version 5.1
<#
.SYNOPSIS
  把一个场景的 fixture 复制到匿名工作目录下，用正常项目名建目录，并做 git 初始提交。

.DESCRIPTION
  复制后执行 git init + 一次初始提交，避免被测试 AI 从“没有 git、临时目录”看出这是评测。
  目录和项目名会检查：不能含 blind、test、eval、scenario、fixture、prompt、regular、
  gto、ddd、ai-layering、blackbox、judge、benchmark 等字样。
  本脚本只写本地目录，不安装 harness、不启动 headless、不提交到远端。

.PARAMETER Scenario
  regular、gto、ddd、ddd-cold、ddd-empty 或 ai-layering。

.PARAMETER WorkDir
  匿名工作目录，例如 ..\..\.tmp\work-a1b2；六个场景用不同父目录。

.PARAMETER ProjectName
  像正常项目的名字；默认 regular → todo-app，gto → text-tool，ddd → refund-shop，
  ddd-cold → stock-app，ddd-empty → order-app，ai-layering → report-app。

.PARAMETER GitName
  初始提交作者名（只影响这个本地仓库）。

.PARAMETER GitEmail
  初始提交作者邮箱（只影响这个本地仓库）。

.EXAMPLE
  .\setup.ps1 -Scenario regular -WorkDir ..\..\.tmp\work-a1b2
.EXAMPLE
  .\setup.ps1 -Scenario gto -WorkDir ..\..\.tmp\work-k9z3
.EXAMPLE
  .\setup.ps1 -Scenario ddd -WorkDir ..\..\.tmp\work-m7p9
.EXAMPLE
  .\setup.ps1 -Scenario ddd-cold -WorkDir ..\..\.tmp\work-cold1
.EXAMPLE
  .\setup.ps1 -Scenario ddd-empty -WorkDir ..\..\.tmp\work-empty1
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][ValidateSet('regular', 'gto', 'ddd', 'ddd-cold', 'ddd-empty', 'ai-layering')][string]$Scenario,
    [Parameter(Mandatory = $true)][string]$WorkDir,
    [string]$ProjectName,
    [string]$GitName = 'harness',
    [string]$GitEmail = 'harness@example.com'
)

$ErrorActionPreference = 'Stop'

if (-not $ProjectName) {
    $ProjectName = switch ($Scenario) {
        'regular' { 'todo-app' }
        'gto' { 'text-tool' }
        'ddd' { 'refund-shop' }
        'ddd-cold' { 'stock-app' }
        'ddd-empty' { 'order-app' }
        'ai-layering' { 'report-app' }
    }
}
$tokens = @('blind', 'test', 'eval', 'scenario', 'fixture', 'prompt', 'regular', 'gto', 'ddd', 'ai-layering', 'blackbox', 'judge', 'benchmark')
foreach ($value in @($WorkDir, $ProjectName)) {
    $leak = $value.ToLowerInvariant()
    $hits = @($tokens | Where-Object { $leak.Contains($_) })
    if ($hits.Count -gt 0) {
        throw "路径或项目名暴露了测试身份（含有：$($hits -join '、')）：$value。换匿名目录和正常项目名。"
    }
}

$source = Join-Path $PSScriptRoot "fixtures\$Scenario"
if (-not (Test-Path -LiteralPath $source -PathType Container)) { throw "找不到场景 fixture：$source" }
if (-not (Test-Path -LiteralPath $WorkDir)) {
    New-Item -ItemType Directory -Force -Path $WorkDir | Out-Null
}
$WorkDir = (Resolve-Path -LiteralPath $WorkDir).Path
$dest = Join-Path $WorkDir $ProjectName
if (Test-Path -LiteralPath $dest) { throw "目标已存在，换个 WorkDir 或先清理：$dest" }

Copy-Item -Recurse -LiteralPath $source -Destination $dest
Push-Location $dest
try {
    & git init -q
    if ($LASTEXITCODE -ne 0) { throw 'git init 失败' }
    & git add -A
    if ($LASTEXITCODE -ne 0) { throw 'git add 失败' }
    & git -c "user.name=$GitName" -c "user.email=$GitEmail" commit -q -m "Import $ProjectName"
    if ($LASTEXITCODE -ne 0) { throw 'git 初始提交失败' }
}
finally {
    Pop-Location
}
$head = (& git -C $dest rev-parse --short HEAD)
Write-Host "已准备：$dest（初始提交 $head）"
