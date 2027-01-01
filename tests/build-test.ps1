# QtTest library only. No application packaging.
param([string]$QtDir = "$PSScriptRoot/../build/qt")
$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$target = "$project/build/desktop"
if (Test-Path "$project/build/cargo/bin/cargo.exe") {
    $env:CARGO_HOME = "$project/build/cargo"
    $env:RUSTUP_HOME = "$project/build/rustup"
    $env:Path = "$env:CARGO_HOME/bin;$env:Path"
}
$env:Path = "$QtDir/bin;$env:Path"
if (!(Test-Path "$QtDir/include/QtWidgets/QtWidgets")) { throw "Provide the Qt 6 MinGW SDK with -QtDir" }
cargo build --manifest-path "$project/Cargo.toml" --target-dir $target --release --locked --lib
if ($LASTEXITCODE) { throw "Rust build failed" }
$includes = @("","QtCore","QtGui","QtWidgets","QtNetwork","QtConcurrent","QtSvg","QtTest") | ForEach-Object { "-I$QtDir/include/$_" }
g++ -std=c++20 -O2 -shared -DQT_NO_DEBUG -DQT_CORE_LIB -DQT_WIDGETS_LIB -DQT_GUI_LIB @includes "$PSScriptRoot/test.cpp" -lpsapi "-L$QtDir/lib" -lQt6Test -lQt6Svg -lQt6Network -lQt6Concurrent -lQt6Widgets -lQt6Gui -lQt6Core "$target/release/libwmplayer.a" -lruntimeobject -lwindowsapp -lsynchronization -lntdll -luserenv -lws2_32 -lbcrypt -lbcryptprimitives -lole32 -lshell32 -ladvapi32 -o "$target/test.dll"
if ($LASTEXITCODE) { throw "Qt build failed" }
