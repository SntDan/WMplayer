# Load the native test library in a process with no Python runtime.
param([int]$Mode=0)
$ErrorActionPreference = "Stop"
$project = (Resolve-Path "$PSScriptRoot/..").Path
$env:Path = "$project/build/qt/bin;$env:Path"
$env:QT_PLUGIN_PATH = "$project/build/qt/plugins"
$env:QT_FONT_DPI = '96'
$env:QT_ENABLE_HIGHDPI_SCALING = '0'
$test = "$project/build/qa/smoke"
$env:APPDATA = $test
New-Item -ItemType Directory -Force "$test/MusicPlayer" | Out-Null
if($Mode -ne 3){
@{volume=0;library_folders=@("$project\build\qa\music")} | ConvertTo-Json | Set-Content "$test/MusicPlayer/settings.json" -Encoding utf8
}
Copy-Item -Recurse -Force "$project/assets" $test
Copy-Item -Recurse -Force "$project/build/reference/playlists" $test
Add-Type -TypeDefinition @"
using System.Runtime.InteropServices;
public static class TestHost {
    [DllImport(@"$project/build/desktop/test.dll", CallingConvention=CallingConvention.Cdecl)]
    public static extern int wm_test([MarshalAs(UnmanagedType.LPUTF8Str)] string dir, int full);
}
"@
$file = switch ($Mode) { 2 {"extended.json"} 3 {"restore.json"} default {"result.json"} }
$resultPath = Join-Path $test $file
if (Test-Path -LiteralPath $resultPath) { Remove-Item -LiteralPath $resultPath }
if ([TestHost]::wm_test($test,$Mode)) { throw 'Window test failed' }
if ((Get-Process -Id $PID).Modules.ModuleName -match '^python.*\.dll$') { throw 'Unexpected Python dependency' }
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$failed = $result.PSObject.Properties | Where-Object { $_.Value -is [bool] -and !$_.Value }
if ($failed) { throw "Failed window checks $($failed.Name -join ', ')" }
Get-Content -LiteralPath $resultPath
