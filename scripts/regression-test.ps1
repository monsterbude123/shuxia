# ShuXia Regression Test v2.1
# Usage: pwsh scripts/regression-test.ps1 [-Quick] [-SkipBuild] [-Browser] [-Port 5174]
#   -Quick     : Skip frontend page HTTP checks and build/typecheck
#   -SkipBuild : Skip Vite build + TypeScript check
#   -Browser   : Also run Playwright browser JS error detection (requires Chrome)
param(
    [switch]$Quick,
    [switch]$SkipBuild,
    [switch]$Browser,
    [int]$Port = 5174
)

$ErrorActionPreference = "Continue"
$BE = "http://127.0.0.1:8765"
$FE = "http://127.0.0.1:$Port"
$script:Pass = 0; $script:Fail = 0; $script:Warn = 0
$ROOT = "$PSScriptRoot\.."

function Ok($msg) { $script:Pass++; Write-Host "  [PASS] $msg" -ForegroundColor Green }
function Bad($msg) { $script:Fail++; Write-Host "  [FAIL] $msg" -ForegroundColor Red }
function Warn($msg) { $script:Warn++; Write-Host "  [WARN] $msg" -ForegroundColor Yellow }

function Test-Api {
    param($Method, $Path, $Name, [int]$Timeout = 15)
    $url = "$BE$Path"
    try {
        $r = Invoke-RestMethod -Uri $url -Method $Method -TimeoutSec $Timeout -ErrorAction Stop
        Ok "$Name (200)"
    } catch {
        $statusCode = $_.Exception.Response.StatusCode.value__
        if ($statusCode -ge 200 -and $statusCode -lt 400) { Ok "$Name ($statusCode)" }
        elseif ($statusCode -eq 404) { Warn "$Name ($statusCode - no data)" }
        else { Bad "$Name ($statusCode)" }
    }
}

function Test-Page {
    param($Path, $Name)
    try {
        $r = Invoke-WebRequest -Uri "$FE$Path" -TimeoutSec 15 -UseBasicParsing -ErrorAction Stop
        Ok "$Name (200)"
    } catch { Bad "$Name (unreachable)" }
}

Write-Host ""
Write-Host "=== ShuXia Regression Test v2.1 === $(Get-Date -Format 'HH:mm:ss')" -ForegroundColor Cyan
Write-Host ""

# 1. Backend Health
Write-Host "[1/5] Backend Health" -ForegroundColor Cyan
Test-Api "GET" "/api/health" "health"
Test-Api "GET" "/api/stats" "stats"

# 2. API Endpoints
Write-Host ""
Write-Host "[2/5] API Endpoints" -ForegroundColor Cyan

$nid = $null; $pkgId = $null
try { $novels = Invoke-RestMethod "$BE/api/writing/novels" -TimeoutSec 10 -ErrorAction Stop; if ($novels.novels -and $novels.novels.Count -gt 0) { $nid = $novels.novels[0].id } } catch {}
try { $packages = Invoke-RestMethod "$BE/api/packages" -TimeoutSec 10 -ErrorAction Stop; if ($packages.packages -and $packages.packages.Count -gt 0) { $pkgId = $packages.packages[0].id } } catch {}

if ($nid) {
    Write-Host "  novelId = $nid"
    Test-Api "POST" "/api/writing/$nid/audit/foreshadows" "audit:foreshadows"
    Test-Api "POST" "/api/writing/$nid/audit/rhythm" "audit:rhythm"
    Test-Api "POST" "/api/writing/$nid/audit/ripple" "audit:ripple"
    Test-Api "POST" "/api/writing/$nid/audit/constitution" "audit:constitution"
    Test-Api "POST" "/api/writing/$nid/audit/creative" "audit:creative"
    Test-Api "GET" "/api/writing/$nid/chapter/1/plan" "chapter:plan"
    Test-Api "GET" "/api/writing/novels" "novels list"
    Test-Api "GET" "/api/writing/chapters/$nid/1" "chapter:get"
} else { Warn "No novel data" }

if ($pkgId) {
    Write-Host "  packageId = $pkgId"
    Test-Api "GET" "/api/packages/$pkgId/dimensions" "dimensions"
    Test-Api "GET" "/api/packages" "packages list"
    Test-Api "GET" "/api/packages/$pkgId/docs" "docs"
    Test-Api "GET" "/api/packages/$pkgId/preview" "preview"
} else { Warn "No package data" }

# 3. Frontend Pages (HTTP 200)
if (-not $Quick) {
    Write-Host ""
    Write-Host "[3/5] Frontend Pages (HTTP 200)" -ForegroundColor Cyan
    $routes = @(
        @{p="/"; n="HomeView"}, @{p="/import"; n="ImportView"},
        @{p="/settings"; n="SettingsView"}, @{p="/world-builder"; n="WorldBuilder"},
        @{p="/writing/novels"; n="NovelManage"}, @{p="/writing/packages"; n="PackageStructure"},
        @{p="/writing/pipeline"; n="PipelineStatus"}
    )
    if ($nid) {
        $routes += @(
            @{p="/writing/$nid"; n="WritingWorkspace"}, @{p="/writing/$nid/overview"; n="DesignOverview"},
            @{p="/writing/design/$nid"; n="PlotDesign"}, @{p="/writing/$nid/cast"; n="CastView"},
            @{p="/writing/$nid/foreshadows"; n="ForeshadowView"}, @{p="/writing/$nid/trails"; n="CharacterTrailView"},
            @{p="/writing/$nid/volume/1"; n="VolumeDesign"}, @{p="/writing/$nid/volume/1/cast"; n="CastAssign"},
            @{p="/writing/$nid/audit"; n="GlobalAudit"}, @{p="/writing/chapter/$nid"; n="ChapterWrite"},
            @{p="/writing/$nid/chapter/1"; n="ChapterRead"}, @{p="/writing/$nid/chapter/1/plan"; n="ChapterPlan"}
        )
    }
    if ($pkgId) { $routes += @(@{p="/packages/$pkgId"; n="PackageDetail"}) }
    foreach ($r in $routes) { Test-Page $r.p $r.n }
}

# 4. Vite Build
if (-not $SkipBuild -and -not $Quick) {
    Write-Host ""
    Write-Host "[4/5] Vite Build" -ForegroundColor Cyan
    Push-Location "$ROOT\frontend"
    try {
        npx vite build 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) { Ok "vite build" } else { Bad "vite build FAILED" }
    } catch { Bad "vite build exception" }
    finally { Pop-Location }
}

# 5. TypeScript Check
if (-not $SkipBuild -and -not $Quick) {
    Write-Host ""
    Write-Host "[5/5] TypeScript Check" -ForegroundColor Cyan
    Push-Location "$ROOT\frontend"
    try {
        npx vue-tsc -b --noEmit 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) { Ok "vue-tsc typecheck" } else { Warn "vue-tsc has warnings (non-blocking)" }
    } catch { Bad "vue-tsc exception" }
    finally { Pop-Location }
}

# Browser JS error detection (optional, requires Chrome + Playwright)
if ($Browser) {
    Write-Host ""
    Write-Host "[BROWSER] JS Error Detection via Playwright" -ForegroundColor Cyan
    $browserScript = @"
const { chromium } = require('playwright');
(async () => {
    const BASE = '$FE'; const NID = '$nid'; const PID = '$pkgId';
    const browser = await chromium.launch({ headless: true, channel: 'chrome' });
    const ctx = await browser.newContext();
    let ok=0, err=0;
    const pages = [['/','Home'],['/import','Import'],['/settings','Settings'],
        ['/world-builder','WorldBuilder'],['/writing/novels','NovelManage'],
        ['/writing/'+NID,'Workspace'],['/writing/'+NID+'/overview','DesignOverview'],
        ['/writing/design/'+NID,'PlotDesign'],['/writing/'+NID+'/cast','CastView'],
        ['/writing/'+NID+'/foreshadows','Foreshadow'],['/writing/'+NID+'/trails','Trails'],
        ['/writing/'+NID+'/volume/1','Volume'],['/writing/'+NID+'/volume/1/cast','CastAssign'],
        ['/writing/'+NID+'/audit','Audit'],['/writing/chapter/'+NID,'ChapterWrite'],
        ['/writing/'+NID+'/chapter/1','ChapterRead'],['/writing/'+NID+'/chapter/1/plan','ChapterPlan'],
        ['/writing/packages','PkgStructure'],['/writing/pipeline','Pipeline'],
        ['/packages/'+PID,'PkgDetail']];
    for (const [p,n] of pages) {
        const page = await ctx.newPage();
        let jsErrs = [];
        page.on('pageerror', e => jsErrs.push(e.message));
        try {
            await page.goto(BASE+p, { waitUntil:'domcontentloaded', timeout:15000 });
            await page.waitForTimeout(1000);
            const hasVite = await page.evaluate(() => (document.body?.innerText||'').includes('[plugin:vite]'));
            if (hasVite) jsErrs.push('VITE_OVERLAY');
            if (jsErrs.length) { err++; console.log('FAIL',n,jsErrs.join('|').substring(0,200)); }
            else { ok++; console.log('OK',n); }
        } catch(e) { err++; console.log('FAIL',n,'timeout'); }
        await page.close();
    }
    await browser.close();
    console.log('Browser: '+ok+'/'+pages.length+' OK, '+err+' failed');
})().catch(e => console.error(e));
"@
    $tmpJs = "$env:TEMP\shuxia-browser-test.js"
    Set-Content -Path $tmpJs -Value $browserScript -Encoding UTF8
    Push-Location "$ROOT\frontend"
    node $tmpJs 2>&1 | ForEach-Object {
        if ($_ -match "^OK") { Ok ($_ -replace "^OK ","") }
        elseif ($_ -match "^FAIL") { Bad ($_ -replace "^FAIL ","") }
        elseif ($_ -match "^Browser:") { Write-Host "  $_" -ForegroundColor Cyan }
    }
    Pop-Location
    Remove-Item $tmpJs -Force -ErrorAction SilentlyContinue
}

# Summary
Write-Host ""
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "  Pass: $Pass  Fail: $Fail  Warn: $Warn"
if ($Fail -eq 0) { Write-Host "  Status: ALL PASS" -ForegroundColor Green }
else { Write-Host "  Status: $Fail FAILURES" -ForegroundColor Red }
Write-Host "====================================="
Write-Host ""

exit $Fail
