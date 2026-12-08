$ErrorActionPreference = 'Stop'
$root = Join-Path $env:USERPROFILE 'niulai-da-pack/live-market'
$files = Get-Item -LiteralPath (Join-Path $root '全市场快照.csv'),(Join-Path $root '周期行情.csv')
$reports = Get-Process PBIDesktop -ErrorAction SilentlyContinue | Where-Object MainWindowTitle -in '牛来行情同步','牛来行情完整版'
foreach ($report in $reports) {
$key = "$($report.Id):$($report.StartTime.Ticks):" + (($files | ForEach-Object { "$($_.Length)-$($_.LastWriteTimeUtc.Ticks)" }) -join ',')
$state = Join-Path $root "$(if ($report.MainWindowTitle -eq '牛来行情完整版') { 'full-' })desktop-refresh.txt"
if ((Test-Path $state) -and [IO.File]::ReadAllText($state) -eq $key) { continue }
$engine = Get-CimInstance Win32_Process -Filter "Name='msmdsrv.exe'" | Where-Object ParentProcessId -eq $report.Id | Select-Object -First 1
if (!$engine) { exit 1 }
$port = (Get-NetTCPConnection -State Listen -OwningProcess $engine.ProcessId | Select-Object -First 1).LocalPort
$bin = Split-Path $report.Path
foreach ($assembly in 'Microsoft.AnalysisServices.Server.Core.dll','Microsoft.AnalysisServices.Server.Tabular.dll') {
    [Reflection.Assembly]::LoadFrom((Join-Path $bin $assembly)) | Out-Null
}
$server = New-Object Microsoft.AnalysisServices.Tabular.Server
try {
    $server.Connect("localhost:$port")
    $model = $server.Databases[0].Model
    foreach ($tableName in '牛来周期行情','全市场快照') {
        $table = $model.Tables.Find($tableName)
        if (!$table -or !$table.Partitions[0].Source.Expression.Contains($root.Replace('\','/'))) { throw "Unexpected data source: $tableName" }
        $table.RequestRefresh('Full')
    }
    $model.SaveChanges() | Out-Null
    foreach ($tableName in '牛来周期行情','全市场快照') {
        if ($model.Tables.Find($tableName).Partitions[0].State -ne 'Ready') { throw "Refresh incomplete: $tableName" }
    }
    [IO.File]::WriteAllText($state,$key)
} finally {
    $server.Disconnect()
}
}
