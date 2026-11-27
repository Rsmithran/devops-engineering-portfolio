param(
  [string]$GitHubOwner = "",
  [string]$JenkinsUrl = "http://localhost:8080",
  [string]$JenkinsUsername = $env:JENKINS_USERNAME,
  [string]$JenkinsApiToken = $env:JENKINS_API_TOKEN,
  [switch]$OverwriteJobs
)
$ErrorActionPreference='Stop'
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw "GitHub CLI is required. Install GitHub CLI and run gh auth login." }
if (-not $GitHubOwner) { $GitHubOwner = (gh api user --jq .login).Trim() }
if (-not $GitHubOwner) { throw "Could not determine GitHub owner." }
if (-not $JenkinsUsername -or -not $JenkinsApiToken) { throw "Set JENKINS_USERNAME and JENKINS_API_TOKEN in this PowerShell session." }

$root=Split-Path -Parent $PSScriptRoot
$demoRoot=Join-Path $root 'demo_repos'
New-Item -ItemType Directory -Path $demoRoot -Force | Out-Null
$repos=@('BuildBot-Demo-Hotfix','BuildBot-Demo-Temp','BuildBot-Demo-Agent','BuildBot-Demo-Release')

function Run-Gh([string[]]$Args) { & gh @Args; if ($LASTEXITCODE -ne 0) { throw "GitHub CLI failed: gh $($Args -join ' ')" } }
function Escape([string]$v){ [System.Security.SecurityElement]::Escape($v) }

foreach($name in $repos){
  $dir=Join-Path $demoRoot $name
  New-Item -ItemType Directory -Path $dir -Force | Out-Null
  if(-not (Test-Path (Join-Path $dir '.git'))){ git -C $dir init | Out-Null }
  @" 
# $name

BuildBot world-class demo repository.

Scenarios supported by Jenkins: SUCCESS, FAILURE, LONG/ABORT_TEST.
"@ | Set-Content (Join-Path $dir 'README.md') -Encoding UTF8
  @"
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup>
</Project>
"@ | Set-Content (Join-Path $dir 'BuildBotDemo.csproj') -Encoding UTF8
  @"
Console.WriteLine("BuildBot demo: $name");
Console.WriteLine("Branch: " + Environment.GetEnvironmentVariable("BUILD_BRANCH"));
Console.WriteLine("Scenario: " + Environment.GetEnvironmentVariable("BUILD_SCENARIO"));
"@ | Set-Content (Join-Path $dir 'Program.cs') -Encoding UTF8
  git -C $dir add .
  git -C $dir -c user.name='BuildBot Demo' -c user.email='buildbot-demo@localhost' commit -m 'BuildBot demo application' --allow-empty | Out-Null
  $full="$GitHubOwner/$name"
  $exists=$true; try { gh repo view $full --json name | Out-Null } catch { $exists=$false }
  if(-not $exists){
    git -C $dir branch -M main
    Run-Gh @('repo','create',$full,'--public','--source',$dir,'--remote','origin','--push')
  } else {
    $remote=git -C $dir remote get-url origin 2>$null
    if(-not $remote){ git -C $dir remote add origin "https://github.com/$full.git" }
    git -C $dir fetch origin | Out-Host
    $hasMain=$false
    try { git -C $dir show-ref --verify --quiet refs/remotes/origin/main; if($LASTEXITCODE -eq 0){$hasMain=$true} } catch {}
    if($hasMain){ git -C $dir checkout -B main origin/main | Out-Host } else {
      git -C $dir branch -M main
    }
    git -C $dir add .
    git -C $dir -c user.name='BuildBot Demo' -c user.email='buildbot-demo@localhost' commit -m 'Refresh BuildBot demo application' --allow-empty | Out-Null
    git -C $dir push -u origin main | Out-Host
  }
  gh repo edit $full --default-branch main | Out-Host
  foreach($branch in @('master','trunk')){
    git -C $dir branch -f $branch main | Out-Host
    git -C $dir push -u origin $branch --force-with-lease | Out-Host
  }
  Write-Host "Repository ready: https://github.com/$full" -ForegroundColor Green
}

$pair="$JenkinsUsername`:$JenkinsApiToken"
$basic=[Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes($pair))
$headers=@{Authorization="Basic $basic"}
try { $crumb=Invoke-RestMethod "$($JenkinsUrl.TrimEnd('/'))/crumbIssuer/api/json" -Headers $headers; if($crumb.crumbRequestField){$headers[$crumb.crumbRequestField]=$crumb.crumb} } catch {}

foreach($name in $repos){
  $job=$name; $repo="https://github.com/$GitHubOwner/$name.git"
  $batch=@"
@echo off
setlocal EnableExtensions
set BUILD_BRANCH=%BRANCH%
set BUILD_SCENARIO=%SCENARIO%
echo ==================================================
echo BuildBot Demo: $name
echo Repository: %GITHUB_URL%
echo Branch: %BRANCH%
echo Scenario: %SCENARIO%
echo Started: %DATE% %TIME%
echo ==================================================
if /I "%SCENARIO%"=="FAILURE" goto FAIL
if /I "%SCENARIO%"=="ABORT_TEST" goto LONG
if /I "%SCENARIO%"=="LONG" goto LONG
:SUCCESS
mkdir artifacts 2>nul
powershell -NoProfile -Command "Start-Sleep -Seconds 8"
dotnet build BuildBotDemo.csproj -c Release
if errorlevel 1 exit /b 1
echo SUCCESS > artifacts\result.txt
echo Repository: %GITHUB_URL% >> artifacts\result.txt
echo Branch: %BRANCH% >> artifacts\result.txt
echo Scenario: %SCENARIO% >> artifacts\result.txt
echo Completed: %DATE% %TIME% >> artifacts\result.txt
exit /b 0
:FAIL
mkdir artifacts 2>nul
echo INTENTIONAL FAILURE SCENARIO > artifacts\failure.txt
echo Repository: %GITHUB_URL% >> artifacts\failure.txt
echo Branch: %BRANCH% >> artifacts\failure.txt
echo ERROR: BuildBot demo intentionally failed for notification testing. >> artifacts\failure.txt
echo ERROR: Check SCENARIO parameter and rerun with SUCCESS. >> artifacts\failure.txt
for /L %%G in (1,1,18) do echo ERROR %%G: simulated build failure detail for developer diagnostics
echo BUILD FAILED
exit /b 1
:LONG
mkdir artifacts 2>nul
echo ABORT TEST: long-running build. Use BuildBot Abort button. > artifacts\abort-test.txt
for /L %%G in (1,1,60) do (
  echo Step %%G/60 - waiting for developer abort...
  powershell -NoProfile -Command "Start-Sleep -Seconds 2"
)
echo LONG BUILD COMPLETED
exit /b 0
"@
  $xml=@"
<?xml version="1.0" encoding="UTF-8"?>
<project>
<actions/><description>BuildBot demo job for $name. Supports SUCCESS, FAILURE, LONG/ABORT_TEST.</description><keepDependencies>false</keepDependencies>
<properties><hudson.model.ParametersDefinitionProperty><parameterDefinitions>
<hudson.model.StringParameterDefinition><name>GITHUB_URL</name><defaultValue>$(Escape $repo)</defaultValue></hudson.model.StringParameterDefinition>
<hudson.model.StringParameterDefinition><name>BRANCH</name><defaultValue>main</defaultValue></hudson.model.StringParameterDefinition>
<hudson.model.StringParameterDefinition><name>SCENARIO</name><defaultValue>SUCCESS</defaultValue></hudson.model.StringParameterDefinition>
</parameterDefinitions></hudson.model.ParametersDefinitionProperty></properties>
<scm class="hudson.plugins.git.GitSCM"><configVersion>2</configVersion><userRemoteConfigs><hudson.plugins.git.UserRemoteConfig><url>$(Escape $repo)</url></hudson.plugins.git.UserRemoteConfig></userRemoteConfigs><branches><hudson.plugins.git.BranchSpec><name>*/`${BRANCH}</name></hudson.plugins.git.BranchSpec></branches><doGenerateSubmoduleConfigurations>false</doGenerateSubmoduleConfigurations><submoduleCfg class="empty-list"/><extensions/></scm>
<canRoam>true</canRoam><disabled>false</disabled><blockBuildWhenDownstreamBuilding>false</blockBuildWhenDownstreamBuilding><blockBuildWhenUpstreamBuilding>false</blockBuildWhenUpstreamBuilding><triggers/><concurrentBuild>true</concurrentBuild>
<builders><hudson.tasks.BatchFile><command>$(Escape $batch)</command></hudson.tasks.BatchFile></builders>
<publishers><hudson.tasks.ArtifactArchiver><artifacts>artifacts/**</artifacts><allowEmptyArchive>false</allowEmptyArchive><onlyIfSuccessful>false</onlyIfSuccessful></hudson.tasks.ArtifactArchiver></publishers><buildWrappers/></project>
"@
  $encoded=[Uri]::EscapeDataString($job); $base=$JenkinsUrl.TrimEnd('/'); $exists=$false
  try { Invoke-RestMethod "$base/job/$encoded/api/json" -Headers $headers | Out-Null; $exists=$true } catch {}
  if($exists -and -not $OverwriteJobs){ Write-Host "$job exists. Use -OverwriteJobs to update." -ForegroundColor Yellow }
  elseif($exists){ Invoke-RestMethod "$base/job/$encoded/config.xml" -Headers $headers -Method Post -ContentType 'application/xml' -Body $xml | Out-Null; Write-Host "Updated Jenkins job: $job" -ForegroundColor Green }
  else { Invoke-RestMethod "$base/createItem?name=$encoded" -Headers $headers -Method Post -ContentType 'application/xml' -Body $xml | Out-Null; Write-Host "Created Jenkins job: $job" -ForegroundColor Green }
}
Write-Host "DONE: 4 repositories, main/master/trunk branches, 4 Jenkins jobs." -ForegroundColor Cyan
