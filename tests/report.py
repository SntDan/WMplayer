"""Export a standalone comparison with original PNG bytes and raw measurements."""
import json
import sys
from base64 import b64encode
from pathlib import Path
from html import escape
from statistics import median

qa=Path(__file__).resolve().parents[1]/"build/qa"
summary=json.loads((qa/"summary.json").read_text())
samples=json.loads((qa/"measurements.json").read_text())
checks={k:v for k,v in samples["native"][-1].items() if type(v)==bool}
labels={"render":"列表视口重绘","startup":"启动至首次窗口抓取","rss":"主进程工作集","discover":"发现文件","metadata":"读取 240 首 FLAC 元数据","cover":"提取单曲内嵌封面","scan":"无元数据缓存扫描","rescan":"命中缓存重扫","load":"加载曲库缓存","save":"缓存序列化及写入","search":"分组搜索与排序","lrc":"解析同步歌词"}
pages={"0":"曲库","1":"歌手","2":"专辑","3":"空队列","4":"无歌词","5":"歌单","search":"分组搜索","album":"专辑详情","artist":"歌手详情","settings":"播放设置"}
pages.update(settings1="设置 · 曲库",settings2="设置 · 歌单",settings3="设置 · 常规",libraryMenu="曲库右键菜单",queueMenu="队列右键菜单",scroll="滚动至曲库末尾",saveDialog="保存歌单弹窗")
pages.update(tooltip="设置悬浮提示",artistMenu="歌手菜单",albumMenu="专辑菜单",playlistMenu="歌单菜单",coverMenu="封面菜单")
pages.update(wide="歌单 · 拉宽窗口",paused="载入并暂停 · 歌词",loaded="载入并暂停 · 队列")
html=["""<!DOCTYPE html><html lang=zh-CN><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>WMplayer 原生版本地对照</title>
<style>
body{max-width:1080px;margin:auto;padding:28px;font:16px/1.65 'Microsoft YaHei',sans-serif;color:#17202b}
h1,h2{line-height:1.35}h2{padding-top:22px;border-top:1px solid #bed0da}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{text-align:right;border-bottom:1px solid #dbe1ea;padding:7px}
td:first-child,th:first-child{text-align:left} .good{color:#006b45}.bad{color:#9b2421}
summary{cursor:pointer;padding:8px 0;font-weight:bold}img{max-width:100%;display:block}
section{display:grid;grid-template-columns:1fr 1fr;gap:10px}pre{white-space:pre-wrap;overflow-wrap:anywhere}
@media(max-width:780px){section{display:block}body{padding:10px;font-size:14px}}
</style>
<h1>WMplayer 原生版本地对照</h1>
<p>Windows · 原版 d479257 · Rust + Qt Widgets 6.10.2 · mpv · 96 DPI</p>
<p>各版分别预热一次，再交替启动各 7 次。表中显示中位数。启动时间从加载应用模块或 DLL 到窗口首次抓取完成。原生版通过测试宿主加载，包含写入就绪标记及轮询开销。两侧均不计 Python 解释器初始化。工作集在初始化完成后等待约 350 毫秒采样，包含宿主，不含 mpv 子进程。最终 EXE 尚未构建。</p>
<table><thead><tr><th>项目</th><th>原版</th><th>原生版</th><th>耗时或内存变化</th></tr></thead><tbody>"""]
for key,label in labels.items():
    a,b,pct=summary[key]
    unit="MiB" if key=="rss" else "ms"
    html.append(f'<tr><td>{label}</td><td>{a:.3f} {unit}</td><td>{b:.3f} {unit}</td><td class="{"good" if pct>0 else "bad"}">{-pct:+.2f}%</td></tr>')
html.append("""</tbody></table>
<p>各项操作在第 1、4、7 轮分别进行 7 组测量，取每轮中位数后再取三轮中位数。文件发现每组 10 次，搜索 50 次，歌词 100 次，封面和列表视口重绘各 5 次，其余每组 1 次。负值表示减少。运行时系统负载会影响结果，尤其是启动和磁盘写入。</p>
<p>使用 240 首 12 秒静音 FLAC，8 位歌手、24 张专辑，首曲有内嵌封面。两种扫描均已有缩略图标记，排除首次生成缩略图和最终缓存落盘。热扫描会核对文件时间戳。搜索词为 artist 0，返回全部三类结果，原生版复用初始化时建立的索引。歌词为 300 行。各实现保留各自的数据转换和排序开销，缓存写入测试包含 JSON 编码和原子替换，原生测试还包含一次 JSON 解码。</p>
""")
def timing(key):
    return median(row[key] for row in samples["native"] if key in row)
html.append(f'<p>原生扫描已生成 JSON 字节。单独测量直接原子写入耗时 {timing("writeBytes"):.3f} ms，内容不变时读取并核对耗时 {timing("compareBytes"):.3f} ms。两项不含扫描及编码。表中的缓存写入保留原测试的解码、再编码和强制写入流程。</p>')
if 'previous' in samples:
    assert len(samples['previous'])==7
    history=json.loads((qa/'baseline-0525/summary.json').read_text())
    html.append('<h2>与上一轮原生版对比</h2><p>存档为上轮实测值，复测为本轮交替运行旧 DLL。变化按本轮值相对复测值计算，负数表示减少。内存单位为 MiB，其他为 ms。</p><table><tr><th>项目</th><th>上轮存档</th><th>上轮 DLL 复测</th><th>本轮</th><th>变化</th></tr>')
    comparison={}
    for k,label in labels.items():
        if k not in history:continue
        prev=median(row[k] for row in samples['previous'] if k in row)
        current=summary[k][1]
        delta=(current/prev-1)*100
        comparison[k]=dict(original=summary[k][0],archived=history[k][1],previous=prev,current=current,changePercent=round(delta,2))
        html.append(f'<tr><td>{label}</td><td>{history[k][1]:.3f}</td><td>{prev:.3f}</td><td>{current:.3f}</td><td>{delta:+.2f}%</td></tr>')
    (qa/'comparison.json').write_text(json.dumps(comparison,indent=2))
    html.append('</table>')
ready=median(r['startup']+r['ipcWait'] for r in samples["native"])
html.append(f'<p>封面提取每轮中位数（ms）为 '+ '，'.join(f'{r["cover"]:.4f}' for r in samples['native'] if 'cover' in r)+'。短时间读盘结果受文件缓存和调度影响较大。</p>')
html.append(f'<p>首帧后等待 mpv IPC 连接中位数 {timing("ipcWait"):.1f} ms，合计约 {ready:.1f} ms。后者是每次首帧与等待相加后取中位数，未测量实际出声延迟。</p>')
html.append('<h2>截图对照</h2><p>左侧为原版，右侧为原生版。点击展开原始窗口截图。像素比较按 RGB 逐点计算，未做缩放、裁切或遮罩。两版读取同一测试歌单目录，暂停截图均定位到首曲 0 秒。</p>')
for i in (1,4,7):
    frames=json.loads((qa/f"pixels-{i}.json").read_text())
    assert set(frames)=={name+".png" for name in pages}
    html.append(f'<p>第 {i} 轮共 {len(frames)} 组，差异像素合计 {sum(v["changed"] for v in frames.values()):,}。</p>')
notes=qa/'run-notes.txt'
if notes.exists():
    html[0]=html[0].replace('<table>', '<p>'+escape(notes.read_text(encoding='utf-8-sig'))+'</p><table>')
def image(path):
    return '<img alt="'+escape(path.stem)+'" src="data:image/png;base64,'+b64encode(path.read_bytes()).decode()+'">'
for name,item in summary["screenshots"].items():
    title=pages.get(Path(name).stem,name)
    html.append(f'<details><summary>{title} · {item["changed"]:,} 个不同像素</summary><section>'+image(qa/'old'/name)+image(qa/'new'/name)+'</section></details>')
if (qa/'pixels-175.json').exists():
    frames=json.loads((qa/'pixels-175.json').read_text())
    assert set(frames)==set(summary["screenshots"])
    html.append(f'<h2>Qt 175% 缩放对照</h2><p>独立运行，未计入性能统计。共 {len(frames)} 组，差异像素合计 {sum(v["changed"] for v in frames.values()):,}。该项不包含在两台显示器间拖动窗口。</p>')
    for name,item in frames.items():
        title=pages[Path(name).stem]
        html.append(f'<details><summary>{title} · {item["changed"]:,} 个不同像素</summary><section>'+image(qa/'old175'/name)+image(qa/'new175'/name)+'</section></details>')
extra=[json.loads((qa/'smoke'/f).read_text()) for f in ('extended.json','restore.json')]
samples['extra']=extra
additional={k:v for result in extra for k,v in result.items() if type(v)==bool and k not in checks}
assert len(samples['native']) == len(samples['reference']) == 7
assert all(v is not False for result in samples['native']+extra for v in result.values())
assert len(summary['screenshots']) == len(pages)
assert {'embeddedImageBytes','folderArtwork'} <= checks.keys()
assert {'dsd_dsf','dsd_dff','apePlayback','apeMetadata','lateEof','playlistCreate','playlistRename','playlistLoad','playlistDelete',
        'savedQueue','resumeTrack','resumeTime'} <= additional.keys()
html.append(f'<h2>原生窗口与播放测试</h2><p>基准最后一轮 {len(checks)} 项检查通过，另有 {len(additional)} 个独立检查项通过。歌单创建、重命名、载入和删除，DSF/DFF 解码，退出后由另一个进程恢复曲目和约 3 秒的暂停位置均经过实测。原版测试数不计入原生版覆盖率。</p>')
html.append('<p>使用静音样本验证 FLAC、MP3、M4A/AAC、裸 AAC、ALAC、WAV、AIFF、Ogg Vorbis、Opus、WMA、DSF 和 DFF 的播放进度。未验证真实音乐音质、物理媒体键、混合 DPI 拖动或长期稳定性。封面测试每组读取首曲 5 次。原版走带封面的完整标签接口，原生版只提取图片并跳过音频属性。对内嵌图片逐字节核对，并验证同目录封面的查找顺序。元数据每组读取整批文件一次，不解码封面。</p>')
if additional.get("apePlayback") and additional.get("apeMetadata"):
    html.append('<p>初次从 APE 切换 DSF 时，前一曲的结束通知导致新曲显示暂停。修复后测试会主动注入迟到的结束事件，并检查 DSF 和 DFF 的实际进度。</p>')
    html.append('<p>另用一秒静音 APE 检查 44.1 kHz、时长和播放进度。未覆盖非静音压缩帧、不同编码版本及完整 APEv2 标签。</p>')
html.append('<p>原版采用固定深色主题。常规设置沿用原版关于文字中的 PyQt6 字样以保持画面相同，实际运行使用 Qt 6 C++ Widgets。截图不涵盖所有系统文件选择器、确认对话框、级联菜单和中文状态。</p>')
root=qa.parents[1]
if 'tooltipShow' in additional:
    html.append('<p>可见窗口中检查了设置按钮的悬浮提示。进入后 250 ms 未显示，750 ms 时已显示，离开后 300 ms 已关闭。</p>'+image(qa/'smoke/tooltip.png'))
sys.path.insert(0,str(root/'build/reference'))
from core.metadata import read_metadata
formats=json.loads((qa/'new/formats.json').read_text(encoding='utf8'))
html.append('<h2>额外音频格式的标签对照</h2><p>对比标题、歌手、专辑、时长、采样率、位深、曲号和碟号。下表仅列出不同字段。时长单位为毫秒。</p><table><tr><th>样本</th><th>字段</th><th>原版</th><th>原生版</th></tr>')
differences=0
for name,track in formats.items():
    old=vars(read_metadata(str(qa/'formats'/name),with_cover=False))
    for field,value in old.items():
        if field not in ('path','cover') and track[field]!=value:
            differences+=1
            html.append('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in (name,field,value,track[field]))+'</tr>')
html.append(f'</table><p>共 {len(formats)} 个样本，{differences} 个字段不同。</p>')
qt=root/'build/qt'
import shutil
files=[qt/'bin'/f'Qt6{m}.dll' for m in ('Core','Gui','Widgets','Svg','Network','Concurrent')]
files.extend(p for d in ('platforms','imageformats','styles','iconengines') for p in (qt/'plugins'/d).rglob('*') if p.is_file())
files.extend(Path(shutil.which('g++')).parent/d for d in ('libgcc_s_seh-1.dll','libstdc++-6.dll','libwinpthread-1.dll'))
files.extend(p for p in (root/'assets').rglob('*') if p.is_file())
old_exe=root/'build/python-final/dist/WMplayer.exe'
sizes={'oldExe':old_exe.stat().st_size if old_exe.exists() else None,'runtime':sum(f.stat().st_size for f in files),'testDll':(root/'build/desktop/test.dll').stat().st_size}
for mode in ('old','new'):
    sizes[mode]=(qa/mode/'MusicPlayer/library_cache.json').stat().st_size
    sizes[mode+'Thumbs']=sum(f.stat().st_size for f in (qa/mode/'MusicPlayer/thumbnails').glob('*.jpg'))
samples['bytes']=sizes
html.append('<h2>磁盘占用</h2><table><tr><th>文件</th><th>原版</th><th>原生版</th><th>变化</th></tr>')
for name,key in [('曲库索引',''),('缩略图','Thumbs')]:
    a,b=sizes['old'+key],sizes['new'+key]
    html.append(f'<tr><td>{name}</td><td>{a:,} B</td><td>{b:,} B</td><td>{100*(b/a-1):+.2f}%</td></tr>')
old_size='已有旧版单文件 EXE %.2f MiB，版本未核实。' % (sizes['oldExe']/1048576) if sizes['oldExe'] else '未找到旧版 EXE。'
html.append('</table><p>'+old_size+'按构建脚本逐文件求和，原生版运行库、插件及资源合计 %.2f MiB，仍须加上用户自行构建的主程序。测试 DLL %.2f MiB，含测试代码，不计入正式版。两侧均不含外部 mpv。无法从这些不同口径推算正式发布体积变化。</p>' % tuple(sizes[k]/1048576 for k in ('runtime','testDll')))
html.append('<h2>原生版载入歌曲后的歌词和队列</h2>')
html.append('<section>'+image(qa/'new/playing.png')+image(qa/'new/queue.png')+'</section>')
html.append('<details><summary>切换中文后的播放队列</summary>'+image(qa/'new/zh.png')+'</details>')
html.append('<details><summary>逐轮结果与检查项</summary><pre>'+escape(json.dumps(samples,indent=2))+'</pre></details></html>')
(qa/'WMplayer-report.html').write_text('\n'.join(html),encoding='utf8')
