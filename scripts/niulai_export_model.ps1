param(
    [Parameter(Mandatory)][int]$DesktopPid,
    [Parameter(Mandatory)][string]$Output
)
$ErrorActionPreference = 'Stop'
$desktop = Get-Process -Id $DesktopPid
if ($desktop.ProcessName -ne 'PBIDesktop') { throw 'Expected Power BI Desktop PID' }
$engines = @(Get-CimInstance Win32_Process -Filter "Name='msmdsrv.exe'" | Where-Object ParentProcessId -eq $DesktopPid)
if ($engines.Count -ne 1) { throw 'Expected one local Power BI engine' }
$ports = @(Get-NetTCPConnection -State Listen -OwningProcess $engines[0].ProcessId | Select-Object -ExpandProperty LocalPort -Unique)
if ($ports.Count -ne 1) { throw 'Expected one local Power BI engine port' }
foreach ($dll in 'Microsoft.AnalysisServices.Server.Core.dll','Microsoft.AnalysisServices.Server.Tabular.dll') {
    [Reflection.Assembly]::LoadFrom((Join-Path (Split-Path $desktop.Path) $dll)) | Out-Null
}
$server = New-Object Microsoft.AnalysisServices.Tabular.Server
try {
    $server.Connect("localhost:$($ports[0])")
    if ($server.Databases.Count -ne 1) { throw 'Expected one open model' }
    $database = $server.Databases[0]
    foreach ($name in '牛来周期行情','全市场快照') {
        if (!$database.Model.Tables.Find($name)) { throw "Missing data table $name" }
    }
    $options = New-Object Microsoft.AnalysisServices.Tabular.SerializeOptions
    $options.IgnoreTimestamps = $true
    $json = [Microsoft.AnalysisServices.Tabular.JsonSerializer]::SerializeDatabase($database, $options)
    $file = [IO.File]::Open($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Output), 'CreateNew')
    try {
        $writer = [IO.StreamWriter]::new($file, [Text.UTF8Encoding]::new($false))
        try { $writer.Write($json) } finally { $writer.Dispose() }
    } finally { $file.Dispose() }
} finally {
    $server.Disconnect()
}
