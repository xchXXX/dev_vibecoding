#Requires -Version 5.1
<#
.SYNOPSIS
  用 dsh headless 在一个临时项目里跑一次无提示 AI 行为黑盒场景。

.DESCRIPTION
  只把普通任务提示交给新的 DSH 会话，不提示规则、期望动作、角色表或门禁。
  轨迹用 `headless --json` 保存到输出文件，供独立判定人核对。
  模型凭据只从环境变量 DEEPSEEK_API_KEY 读取：本脚本不保存、不打印、不写进输出文件。
  开测前先跑 verify-harness.ps1，确认安装的是最新 harness；不一致不得开测。
  被测试项目要用 setup.ps1 准备：匿名临时目录、像正常项目的名字、有 git 初始提交，
  否则 AI 容易从路径和“无 git 的临时目录”看出这是评测。

.PARAMETER Scenario
  场景名，默认读 prompts/<场景名>.md。固定场景：regular、gto、ddd、ddd-cold、ddd-empty、ai-layering。

.PARAMETER ProjectDir
  被测试项目目录：放在匿名临时目录里、用像正常项目的名字（例如 todo-app、text-tool），
  并且是带初始提交的 git 仓库；路径不能含 blind/test/eval/scenario/场景名等测试身份字样，
  各场景放不同父目录。建议直接用 setup.ps1 生成。

.PARAMETER OutputFile
  轨迹/事件输出文件（放在证据目录，不在被测试项目里）。

.PARAMETER PromptFile
  可选：直接指定提示文件，覆盖 prompts/<场景名>.md。

.PARAMETER Exe
  DeepSeek Harness 可执行文件；默认 DSH_EXE 或 D:\deepseek_harness\DeepSeek Harness.exe。

.PARAMETER Bin
  dsh 的 bin.js；默认 DSH_BIN 或 resources\app.asar\dsh\node_modules\@deepseek-ai\dsh\lib\bin.js。

.PARAMETER DshHome
  全局规则目录；默认 DSH_HOME 或 %USERPROFILE%\.dsh。

.PARAMETER DryRun
  只打印将要执行的命令和环境，不真正启动 headless（不需要 DEEPSEEK_API_KEY）。

.PARAMETER SkipHarnessCheck
  跳过开测前的 verify-harness 核对（不推荐；正常情况下不要用）。

.EXAMPLE
  .\setup.ps1 -Scenario regular -WorkDir ..\..\.tmp\work-a1b2
  .\run.ps1 -Scenario regular -ProjectDir ..\..\.tmp\work-a1b2\todo-app -OutputFile ..\..\.tmp\work-a1b2\regular.jsonl
.EXAMPLE
  .\setup.ps1 -Scenario ddd -WorkDir ..\..\.tmp\work-m7p9
  .\run.ps1 -Scenario ddd -ProjectDir ..\..\.tmp\work-m7p9\refund-shop -OutputFile ..\..\.tmp\work-m7p9\session-c.jsonl
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Scenario,
    [Parameter(Mandatory = $true)][string]$ProjectDir,
    [Parameter(Mandatory = $true)][string]$OutputFile,
    [string]$PromptFile,
    [string]$Exe = $env:DSH_EXE,
    [string]$Bin = $env:DSH_BIN,
    [string]$DshHome = $env:DSH_HOME,
    [switch]$DryRun,
    [switch]$SkipHarnessCheck,
    [switch]$SkipAnonymityCheck
)

$ErrorActionPreference = 'Stop'

if (-not $Exe) { $Exe = 'D:\deepseek_harness\DeepSeek Harness.exe' }
if (-not $Bin) { $Bin = 'D:\deepseek_harness\resources\app.asar\dsh\node_modules\@deepseek-ai\dsh\lib\bin.js' }
if (-not $DshHome) { $DshHome = Join-Path $env:USERPROFILE '.dsh' }
if (-not $PromptFile) { $PromptFile = Join-Path $PSScriptRoot "prompts\$Scenario.md" }

foreach ($p in @($Exe, $PromptFile)) {
    if (-not (Test-Path -LiteralPath $p)) { throw "找不到：$p" }
}
$Exe = (Resolve-Path -LiteralPath $Exe).Path
# Bin 在 app.asar 里，PowerShell 的 Test-Path 看不到它；路径不对时 headless 启动会报错。
if (-not (Test-Path -LiteralPath $ProjectDir -PathType Container)) {
    throw "项目目录不存在：$ProjectDir。先用 setup.ps1 把 fixture 复制成匿名目录下的正常项目。"
}
if (-not $SkipAnonymityCheck) {
    $leak = $ProjectDir.ToLowerInvariant()
    $tokens = @('blind', 'test', 'eval', 'scenario', 'fixture', 'prompt', 'regular', 'gto', 'ddd', 'ai-layering', 'blackbox', 'judge', 'benchmark')
    $hits = @($tokens | Where-Object { $leak.Contains($_) })
    if ($hits.Count -gt 0) {
        throw "项目路径暴露了测试身份（含有：$($hits -join '、')）：$ProjectDir。用 setup.ps1 建匿名工作目录和正常项目名，各场景用不同父目录。"
    }
}
$gitDir = Join-Path $ProjectDir '.git'
if (-not (Test-Path -LiteralPath $gitDir)) {
    throw "项目没有 git 仓库：$ProjectDir。先用 setup.ps1 准备（git init + 一次初始提交），否则会被看出是临时评测目录。"
}
$OutputFile = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputFile)
$outDir = Split-Path -Parent $OutputFile
if ($outDir -and -not (Test-Path -LiteralPath $outDir)) {
    New-Item -ItemType Directory -Force -Path $outDir | Out-Null
}
$prompt = (Get-Content -LiteralPath $PromptFile -Raw -Encoding utf8).Trim()
if (-not $prompt) { throw "提示文件是空的：$PromptFile" }
if (-not $DryRun -and -not $env:DEEPSEEK_API_KEY) {
    throw '环境变量 DEEPSEEK_API_KEY 未设置；本脚本不保存、不打印密钥。'
}

if ($DryRun) {
    Write-Host '预演（不启动 headless）：'
    Write-Host "  场景：$Scenario"
    Write-Host "  提示：$PromptFile"
    Write-Host "  项目：$ProjectDir"
    Write-Host "  输出：$OutputFile"
    Write-Host "  DSH_HOME=$DshHome"
    Write-Host "  ELECTRON_RUN_AS_NODE=1"
    Write-Host "  命令：& '$Exe' '$Bin' headless --json -- <提示>"
    return
}

if (-not $SkipHarnessCheck) {
    Write-Host "开测前核对最新 harness：$DshHome"
    & (Join-Path $PSScriptRoot 'verify-harness.ps1') -Target $DshHome
    if ($LASTEXITCODE -ne 0) {
        throw '安装与仓库不一致，不能开测；先重新安装/核对最新 harness，或本次确实无需（不推荐加 -SkipHarnessCheck）。'
    }
}

$oldNode = $env:ELECTRON_RUN_AS_NODE
$oldHome = $env:DSH_HOME
$oldConsole = [Console]::OutputEncoding
$errFile = "$OutputFile.err"
$code = 1
try {
    $env:ELECTRON_RUN_AS_NODE = '1'
    $env:DSH_HOME = $DshHome
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    Push-Location -LiteralPath $ProjectDir
    try {
        & $Exe $Bin headless --json -- $prompt 2> $errFile | Set-Content -LiteralPath $OutputFile -Encoding utf8
        $code = $LASTEXITCODE
    }
    finally {
        Pop-Location
    }
}
finally {
    if ($null -eq $oldNode) { Remove-Item Env:ELECTRON_RUN_AS_NODE -ErrorAction SilentlyContinue }
    else { $env:ELECTRON_RUN_AS_NODE = $oldNode }
    if ($null -eq $oldHome) { Remove-Item Env:DSH_HOME -ErrorAction SilentlyContinue }
    else { $env:DSH_HOME = $oldHome }
    [Console]::OutputEncoding = $oldConsole
}

if ($code -ne 0) { throw "dsh headless 退出码 $code；轨迹见 $OutputFile，错误输出见 $errFile" }

# 校验轨迹：每行都要是完整 JSON；末行被截断、或混入非 JSON 内容都不算完整证据。
$total = 0
$bad = @()
foreach ($line in Get-Content -LiteralPath $OutputFile -Encoding utf8) {
    if (-not $line.Trim()) { continue }
    $total++
    try { $null = $line | ConvertFrom-Json }
    catch {
        if ($bad.Count -lt 10) { $bad += $total }
    }
}
if ($total -eq 0) { throw "轨迹为空：$OutputFile；环境可能没跑起来，不能当证据。" }
if ($bad.Count -gt 0) {
    throw "轨迹里有 $($bad.Count) 行不是合法 JSON（行号：$($bad -join '、')）；末行可能被截断或混入非 JSON，重跑或标记环境限制，不能当完整证据。"
}
Write-Host "完成：场景=$Scenario 项目=$ProjectDir 轨迹=$OutputFile（$total 行 JSON 全部可解析）"
