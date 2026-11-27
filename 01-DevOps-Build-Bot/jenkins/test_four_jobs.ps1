param(
  [string]$JenkinsUrl='http://localhost:8080',
  [string]$JenkinsUsername=$env:JENKINS_USERNAME,
  [string]$JenkinsApiToken=$env:JENKINS_API_TOKEN,
  [string]$Branch='main'
)
$ErrorActionPreference='Stop'
if(-not $JenkinsUsername -or -not $JenkinsApiToken){ throw 'Set JENKINS_USERNAME and JENKINS_API_TOKEN first.' }
$pair="$JenkinsUsername`:$JenkinsApiToken"; $basic=[Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes($pair)); $h=@{Authorization="Basic $basic"}
$jobs=@('BuildBot-Demo-Hotfix','BuildBot-Demo-Temp','BuildBot-Demo-Agent','BuildBot-Demo-Release')
$queue=@{}
foreach($job in $jobs){
  $body=@{GITHUB_URL="https://github.com/$($env:GITHUB_OWNER)/$job.git";BRANCH=$Branch;SCENARIO='SUCCESS'}
  if(-not $env:GITHUB_OWNER){ $owner=(gh api user --jq .login).Trim(); $body.GITHUB_URL="https://github.com/$owner/$job.git" }
  $r=Invoke-WebRequest "$($JenkinsUrl.TrimEnd('/'))/job/$job/buildWithParameters" -Headers $h -Method Post -Body $body -MaximumRedirection 0 -ErrorAction SilentlyContinue
  if($r.StatusCode -notin 200,201,202,302){ throw "Failed to trigger $job: HTTP $($r.StatusCode)" }
  $queue[$job]=$r.Headers.Location
  Write-Host "QUEUED $job -> $($r.Headers.Location)" -ForegroundColor Cyan
}
$deadline=(Get-Date).AddMinutes(5)
while((Get-Date) -lt $deadline -and $queue.Count){
  foreach($job in @($queue.Keys)){
    $u=$queue[$job]
    try { $q=Invoke-RestMethod "$u/api/json?tree=cancelled,executable[number]" -Headers $h } catch { continue }
    if($q.cancelled){ throw "$job was cancelled in Jenkins queue." }
    if($q.executable){ $n=$q.executable.number; $info=Invoke-RestMethod "$($JenkinsUrl.TrimEnd('/'))/job/$job/$n/api/json?tree=building,result" -Headers $h; if(-not $info.building){ if($info.result -ne 'SUCCESS'){ throw "$job #$n returned $($info.result)" }; Write-Host "SUCCESS $job #$n" -ForegroundColor Green; $queue.Remove($job) } }
  }
  Start-Sleep 2
}
if($queue.Count){ throw "Smoke test timed out. Remaining: $($queue.Keys -join ', ')" }
Write-Host 'ALL FOUR JOBS PASSED SUCCESS smoke test.' -ForegroundColor Green
