# 重现测试

`tests/` 中的脚本仅用于开发和原版对照。需要 Git、FFmpeg、Python 3.12、原版依赖、psutil 和 Pillow。测试数据与结果位于 `build/qa/`，不会在用户曲库中创建文件。基准原版取自本仓库提交 `d479257`。

```powershell
python -m pip install -r tests/requirements.txt
python tests/fixtures.py
python tests/dsd.py
python tests/ape.py
powershell -NoProfile -File tests/build-test.ps1
$env:WM_TEST_VISIBLE = '1'
powershell -NoProfile -Sta -File tests/smoke.ps1 -Mode 2
Remove-Item Env:WM_TEST_VISIBLE
powershell -NoProfile -Sta -File tests/smoke.ps1 -Mode 3
python tests/compare.py
python tests/compare.py --hidpi
python tests/report.py
```

测试库使用 QtTest 和独立入口。smoke.ps1 在没有 Python 的进程中验证窗口与曲库。compare.py 在两个单独的 Python 进程中分别启动旧程序和原生 DLL，通过 Qt 控件执行交互，保存未修改的窗口截图、原始测量值和汇总。测试入口的启动时间与内存不能直接当作最终 EXE 的结果。
报告输出为 `build/qa/WMplayer-report.html`，包含原始截图与逐轮数据。模式 2 和 3 按顺序在不同进程中运行，用于检查保存和恢复。

界面对照在第 1、4、7 轮分别检查 25 个状态，涵盖普通及宽窗口歌单、暂停时的歌词与队列、滚动到末尾的曲库、设置各标签页、右键菜单、保存歌单对话框和悬浮提示。两版使用同一隔离歌单目录，每次重新抓图，按 RGB 原始像素比较。脚本在启动子进程前统一设置 Qt 字体 DPI 和缩放，避免两个运行库继承不同的显示参数。单独使用 `--hidpi` 验证 Qt 175% 缩放，结果不计入性能测试。任一截图缺失、尺寸不同或有像素差异，脚本会以非零状态退出。

有本机上轮存档 `build/qa/baseline-0525/test.dll` 和 `summary.json` 时，可在普通基准命令增加 `--previous`，同时交替复测上轮 DLL。使用 `--resume` 从中断处继续，失败原因应记录在 `build/qa/run-notes.txt`。表中首帧和 mpv IPC 就绪时间分开记录。列表重绘时间包含 Qt 视口截图的开销，不代表持续帧率。

原版采用固定深色主题。为保持画面一致，常规设置仍显示原版的 “UI: PyQt6” 文案。实际使用 Qt Widgets C++ 接口，正式版不加载 PyQt 或 Python。
