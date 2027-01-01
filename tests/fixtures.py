"""Create a disposable, silent test library and unpack the exact Git baseline."""
from pathlib import Path
from subprocess import run
from zipfile import ZipFile
import shutil
from mutagen.flac import FLAC, Picture

root = Path(__file__).resolve().parents[1]
qa = root / "build/qa"
for folder in ("old","new","music","formats"):
    (qa/folder).mkdir(parents=True,exist_ok=True)
archive=root/"build/reference.zip"
run(["git","archive","--format=zip","d479257","-o",archive],cwd=root,check=True)
with ZipFile(archive) as z:
    z.extractall(root/"build/reference")
blank=qa/"blank.flac"
ffmpeg=["ffmpeg","-loglevel","error","-y"]
run(ffmpeg+["-f","lavfi","-i","anullsrc=r=44100:cl=stereo","-t","12","-c:a","flac",blank],check=True)
for i in range(240):
    path=qa/"music"/f"{i:03}.flac"
    shutil.copy(blank,path)
    f=FLAC(path)
    f["title"]=f"Track {i:03}"
    f["album"]=f"Album {i//10:02}"
    f["artist"]=f"Artist {i//30:02}"
    f["tracknumber"]=str(i%10+1)
    f["discnumber"]="1"
    if not i:
        pic=Picture()
        pic.type=3
        pic.mime="image/png"
        pic.data=(root/"assets/wmplayer.png").read_bytes()
        f.add_picture(pic)
    f.save()
(qa/"music/000.lrc").write_text("\n".join(f"[{i//60:02}:{i%60:02}.00]Line {i}" for i in range(300)),encoding="utf8")
for ext,codec in [("mp3","libmp3lame"),("m4a","aac"),("wav","pcm_s16le"),("aiff","pcm_s16be"),("ogg","libvorbis"),("opus","libopus"),("wma","wmav2"),("aac","aac"),("alac.m4a","alac")]:
    run(ffmpeg+["-i",blank,"-t","1","-metadata","title=测试","-metadata","artist=Artist","-c:a",codec,qa/"formats"/("test."+ext)],check=True)
