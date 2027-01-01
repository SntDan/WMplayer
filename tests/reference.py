import time,os,sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
qa=root/'build/qa'
suffix='175' if '--hidpi' in sys.argv else ''
old=qa/('old'+suffix)
os.environ['QT_FONT_DPI']='96'
os.environ.update(APPDATA=str(old), QT_QPA_PLATFORM='windows')
sys.path.insert(0,str(root/'build/reference'))
cfg=old/'MusicPlayer'
cfg.mkdir(parents=True,exist_ok=True)
(cfg/'settings.json').write_text(json.dumps({'library_folders':[str(qa/'music')],'volume':0}))
(cfg/'queue.m3u8').write_text('',encoding='utf8')
start=time.perf_counter()
from core.windows_identity import configure_windows_identity
configure_windows_identity()
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QIcon
from core import config
# Give both players the same isolated playlist source, including its displayed path.
config.default_playlists_dir = lambda: str(qa/('new'+suffix)/'playlists')
config.default_library_dir = lambda: str(qa/('new'+suffix)/'library')
from ui.main_window import MainWindow
from ui.tooltips import HoverToolTips
app=QApplication([])
tips=HoverToolTips(app)
app.setWindowIcon(QIcon(str(root/'assets/wmplayer.ico')))
w=MainWindow()
w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
w.move(app.primaryScreen().availableGeometry().topLeft() + QPoint(50,50))
w.show()
app.processEvents()
frame=w.grab()
assert (w.width(),w.height())==(983,760)
assert frame.size()==w.size()*frame.devicePixelRatio()
startup=(time.perf_counter()-start)*1000
from PyQt6.QtTest import QTest
import psutil
while w._library._scanning: QTest.qWait(10)
QTest.qWait(350)
info={'startup':startup,'rss':psutil.Process().memory_info().rss/1048576,'count':len(w._library)}
if 'full' in sys.argv:
    from core import library,lrc
    from ui.library_panel import _group_search_results
    from statistics import median
    def measure(name,fn,n=1):
        times=[]
        for _ in range(7):
            t=time.perf_counter()
            for i in range(n): fn()
            times.append((time.perf_counter()-t)*1000/n)
        info[name]=median(times)
    text=(qa/'music/000.lrc').read_text()
    files=[str(qa/'music')]
    measure('metadata', lambda: [library.read_metadata(t.path, with_cover=False) for t in w._library.tracks])
    measure('cover', lambda: library.read_metadata(w._library.tracks[0].path, with_cover=True), 5)
    measure('discover',lambda:library._discover_audio_files(files),10)
    measure('lrc',lambda:lrc.parse(text),100)
    measure('search',lambda:_group_search_results(w._library.tracks,'artist 0'),50)
    measure('load',lambda:library.Library(str(cfg/'library_cache.json')))
    measure('save',w._library._save_cache)
    measure('scan',lambda:library._ScanRunnable(files,{},library._ScanSignals()).run())
    cache=w._library._build_cache_dict()
    measure('rescan',lambda:library._ScanRunnable(files,cache,library._ScanSignals()).run())
    for i in [3,0,1,2,4,5,0]:
        QTest.mouseClick(w.segmented._group.button(i),Qt.MouseButton.LeftButton)
        QTest.qWait(270)
        assert w.stack.currentIndex()==i
        w.grab().save(str(old/f'{i}.png'))
        if i==5:
            w.resize(1400,850)
            QTest.qWait(350)
            w.grab().save(str(old/'wide.png'))
            w.resize(983,760)
            QTest.qWait(350)
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QTabWidget
    def menu_shot(panel,name,view=None,handler=None):
        def snap():
            popup=app.activePopupWidget()
            if popup:
                popup.setActiveAction(None)
                popup.grab().save(str(old/(name+'.png')))
                popup.close()
        QTimer.singleShot(120,snap)
        view = view or panel.list
        (handler or panel._on_context_menu)(view.visualItemRect(view.item(0)).center())
    button=w.player_panel.btn_settings
    tips._hover(button,button.mapToGlobal(button.rect().center()))
    QTest.qWait(750)
    assert tips._popup.isVisible()
    tips._popup.grab().save(str(old/'tooltip.png'))
    tips._hide()
    menu_shot(w.library_panel,'libraryMenu')
    bar=w.library_panel.list.verticalScrollBar()
    bar.setValue(bar.maximum())
    QTest.qWait(300)
    from PyQt6.QtCore import QEvent
    viewport=w.library_panel.list.viewport()
    app.sendEvent(viewport,QEvent(QEvent.Type.Leave))
    w.grab().save(str(old/'scroll.png'))
    measure('render',viewport.grab,5)
    bar.setValue(0)
    QTest.keyClicks(w.library_panel.search,'artist 0')
    QTest.qWait(450)
    w.grab().save(str(old/'search.png'))
    w.library_panel.search.clear()
    QTest.qWait(160)
    def click(widget):
        QTest.mouseClick(widget,Qt.MouseButton.LeftButton)
        QTest.qWait(250)
    def first(view):
        QTest.mouseClick(view.viewport(),Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,view.visualItemRect(view.item(0)).center())
        QTest.qWait(250)
    click(w.segmented._group.button(1))
    menu_shot(w.artists_panel,'artistMenu',w.artists_panel.list_artists,w.artists_panel._on_artist_context_menu)
    first(w.artists_panel.list_artists)
    w.grab().save(str(old/'artist.png'))
    click(w.segmented._group.button(2))
    menu_shot(w.albums_panel,'albumMenu',w.albums_panel.list_albums,w.albums_panel._on_album_context_menu)
    first(w.albums_panel.list_albums)
    w.grab().save(str(old/'album.png'))
    from PyQt6.QtCore import QTimer
    click(w.segmented._group.button(5))
    menu_shot(w.playlists_panel,'playlistMenu')
    def snap_settings():
        dialog=app.activeModalWidget()
        if dialog:
            dialog.grab().save(str(old/'settings.png'))
            tabs=dialog.findChild(QTabWidget)
            for i in range(1,tabs.count()):
                tabs.setCurrentIndex(i)
                QTest.qWait(100)
                dialog.grab().save(str(old/f'settings{i}.png'))
            dialog.reject()
    QTimer.singleShot(260,snap_settings)
    click(w.player_panel.btn_settings)
    w._play_library_from(w._library.tracks[0].path)
    QTest.qWait(850)
    w._engine.pause()
    QTest.qWait(200)
    w._engine.seek(0)
    click(w.segmented._group.button(4))
    QTest.qWait(450)
    w.grab().save(str(old/'paused.png'))
    click(w.segmented._group.button(3))
    w.grab().save(str(old/'loaded.png'))
    menu_shot(w.queue_panel,'queueMenu')
    menu_shot(w.queue_panel,'coverMenu',handler=lambda _:w._on_player_cover_context_menu(w.mapToGlobal(QPoint(90,90))))
    def save_shot():
        d=app.activeModalWidget()
        if d:
            d.grab().save(str(old/'saveDialog.png'))
            d.reject()
    QTimer.singleShot(150,save_shot)
    click(w.queue_panel.btn_save)
w.close()
print(json.dumps(info))
