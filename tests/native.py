"""Test-only host for the native DLL, no PyQt imports."""
import sys, ctypes, time, os, json, shutil, threading
from pathlib import Path
root=Path(__file__).resolve().parents[1]
qa=root/'build/qa'
previous='--previous' in sys.argv
new=qa/('previous' if previous else 'new175' if '--hidpi' in sys.argv else 'new')
cfg=new/'MusicPlayer'
cfg.mkdir(exist_ok=True,parents=True)
(new/'ready').unlink(missing_ok=True)
(new/'result.json').unlink(missing_ok=True)
for name in ['settings.json','queue.m3u8','queue_original.m3u8']:
    (cfg/name).unlink(missing_ok=True)
(cfg/'settings.json').write_text(json.dumps({'library_folders':[str(qa/'music')],'volume':0}))
shutil.copytree(root/'assets',new/'assets',dirs_exist_ok=True)
shutil.copytree(root/'build/reference/playlists',new/'playlists',dirs_exist_ok=True)
os.environ['QT_FONT_DPI']='96'
os.environ.update(APPDATA=str(new),QT_QPA_PLATFORM='windows',QT_PLUGIN_PATH=str(root/'build/qt/plugins'))
dirs=[os.add_dll_directory(str(d)) for d in (root/'build/qt/bin',Path(shutil.which('g++')).parent)]
def wait():
    global elapsed
    while not (new/'ready').exists():
        time.sleep(.001)
    elapsed=(time.perf_counter()-start)*1000
thread=threading.Thread(target=wait,daemon=True)
thread.start()
start=time.perf_counter()
lib=ctypes.CDLL(str(qa/'baseline-0525/test.dll' if previous else root/'build/desktop/test.dll'))
lib.wm_test(str(new).encode(),int('full' in sys.argv))
thread.join()
report=json.loads((new/'result.json').read_text())
report['startup']=elapsed
print(json.dumps(report))
