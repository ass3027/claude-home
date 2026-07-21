<#
.SYNOPSIS
  프로젝트 메타데이터를 감지해 <project>/.claude/.review-meta.json 에 캐시한다.
  캐시가 이미 있으면 재분석하지 않고 그대로 출력한다(-Force 로 강제 재분석).
#>
param(
    [string]$ProjectPath = ".",
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path $ProjectPath).Path
$cacheDir = Join-Path $root ".claude"
$cacheFile = Join-Path $cacheDir ".review-meta.json"

# 1. 캐시 확인 — 있으면 그대로 반환 (최초 1회 보장)
if ((Test-Path $cacheFile) -and -not $Force) {
    Write-Output "[cache-hit] $cacheFile"
    Get-Content $cacheFile -Raw
    return
}

function Test-File($name) { Test-Path (Join-Path $root $name) }

# 2. 스택 감지
$stack = "unknown"; $buildCmd = $null; $testCmd = $null
if ((Test-File "build.gradle") -or (Test-File "build.gradle.kts")) {
    $stack = "spring"
    $gw = if (Test-File "gradlew.bat") { ".\gradlew.bat" } else { "./gradlew" }
    $buildCmd = "$gw build -x test"; $testCmd = "$gw test"
}
elseif (Test-File "pom.xml") {
    $stack = "spring"; $buildCmd = "mvn package -DskipTests"; $testCmd = "mvn test"
}
elseif (Test-File "package.json") {
    $pkg = Get-Content (Join-Path $root "package.json") -Raw | ConvertFrom-Json
    $deps = @()
    if ($pkg.dependencies) { $deps += $pkg.dependencies.PSObject.Properties.Name }
    if ($pkg.devDependencies) { $deps += $pkg.devDependencies.PSObject.Properties.Name }
    if ($deps -contains "vue") { $stack = "vue" } else { $stack = "node" }
    $scripts = if ($pkg.scripts) { $pkg.scripts.PSObject.Properties.Name } else { @() }
    if ($scripts -contains "build") { $buildCmd = "npm run build" }
    if ($scripts -contains "test")  { $testCmd  = "npm run test" }
}
elseif ((Test-File "requirements.txt") -or (Test-File "pyproject.toml")) {
    $stack = "python"
    $reqText = ""
    if (Test-File "requirements.txt") { $reqText = Get-Content (Join-Path $root "requirements.txt") -Raw }
    if ($reqText -match "(?i)fastapi") { $stack = "fastapi" }
    if (Test-Path (Join-Path $root "tests")) { $testCmd = "pytest" }
}

# 3. git remote / branch / tracker
$remote = $null; $branch = $null
try { $remote = (git -C $root remote get-url origin 2>$null).Trim() } catch {}
try { $branch = (git -C $root rev-parse --abbrev-ref HEAD 2>$null).Trim() } catch {}

$tracker = "unknown"; $gitlab = $null
if ($remote) {
    if ($remote -match "github\.com") {
        $tracker = "github"
    } else {
        $tracker = "gitlab"
        # http(s)://host[:port]/group/sub/project(.git)
        if ($remote -match "^https?://([^/]+)/(.+?)(\.git)?$") {
            $gitlab = [ordered]@{ host = $Matches[1]; projectPath = $Matches[2] }
        } elseif ($remote -match "git@([^:]+):(.+?)(\.git)?$") {
            $gitlab = [ordered]@{ host = $Matches[1]; projectPath = $Matches[2] }
        }
    }
}

# 4. reviewDir / agentsDoc
$reviewDir = if (Test-Path (Join-Path $root "tasks\reviews")) { "tasks/reviews" } else { ".claude/reviews" }
$agentsDoc = $null
foreach ($d in @("CLAUDE.md", "AGENTS.md")) { if (Test-File $d) { $agentsDoc = $d; break } }

# 5. 캐시 기록
$meta = [ordered]@{
    name       = Split-Path $root -Leaf
    stack      = $stack
    buildCmd   = $buildCmd
    testCmd    = $testCmd
    git        = [ordered]@{ remote = $remote; branch = $branch }
    tracker    = $tracker
    gitlab     = $gitlab
    reviewDir  = $reviewDir
    agentsDoc  = $agentsDoc
    analyzedAt = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
}

if (-not (Test-Path $cacheDir)) { New-Item -ItemType Directory -Path $cacheDir | Out-Null }
$json = $meta | ConvertTo-Json -Depth 6
Set-Content -Path $cacheFile -Value $json -Encoding utf8

Write-Output "[cache-written] $cacheFile"
$json
