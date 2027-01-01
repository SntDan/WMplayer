# Run manually to build the Windows player. No Python runtime is required.
param([string]$QtDir = "$PSScriptRoot/../build/qt")
$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$target = "$project/build/desktop"
$dest = "$project/dist"
if (Test-Path "$project/build/cargo/bin/cargo.exe") {
    $env:CARGO_HOME = "$project/build/cargo"
    $env:RUSTUP_HOME = "$project/build/rustup"
    $env:Path = "$env:CARGO_HOME/bin;$env:Path"
}
$env:Path = "$QtDir/bin;$env:Path"
if (!(Test-Path "$QtDir/include/QtWidgets/QtWidgets")) { throw "Provide the Qt 6 MinGW SDK with -QtDir" }
cargo build --manifest-path "$project/Cargo.toml" --target-dir $target --release --locked --lib
if ($LASTEXITCODE) { throw "Rust build failed" }
New-Item -ItemType Directory -Force $dest | Out-Null
$includes = @("","QtCore","QtGui","QtWidgets","QtNetwork","QtConcurrent","QtSvg") | ForEach-Object { "-I$QtDir/include/$_" }
$sources = Get-ChildItem "$project/qt/*.cpp" | ForEach-Object FullName
$icon = "$project/assets/wmplayer.ico" -replace '\\','/'
[System.IO.File]::WriteAllText("$target/icon.rc", ('1 ICON "' + $icon + '"'), [Text.UTF8Encoding]::new($false))
windres -i "$target/icon.rc" -o "$target/icon.o"
if ($LASTEXITCODE) { throw "Icon resource failed" }
g++ -std=c++20 -O2 -mwindows -DQT_NO_DEBUG -DQT_CORE_LIB -DQT_WIDGETS_LIB -DQT_GUI_LIB @includes @sources "$target/icon.o" "-L$QtDir/lib" -lQt6Svg -lQt6Network -lQt6Concurrent -lQt6Widgets -lQt6Gui -lQt6Core "$target/release/libwmplayer.a" -lruntimeobject -lwindowsapp -lsynchronization -lntdll -luserenv -lws2_32 -lbcrypt -lbcryptprimitives -lole32 -lshell32 -ladvapi32 -o "$dest/WMplayer.exe"
if ($LASTEXITCODE) { throw "Qt build failed" }
Copy-Item -Recurse -Force "$project/assets" $dest
foreach ($module in 'Core','Gui','Widgets','Svg','Network','Concurrent') {
    Copy-Item "$QtDir/bin/Qt6$module.dll" $dest -Force
}
foreach ($folder in 'platforms','imageformats','styles','iconengines') {
    Copy-Item -Recurse -Force "$QtDir/plugins/$folder" $dest
}
foreach ($dll in 'libgcc_s_seh-1.dll','libstdc++-6.dll','libwinpthread-1.dll') {
    Copy-Item (Get-Command $dll).Source $dest -Force
}
