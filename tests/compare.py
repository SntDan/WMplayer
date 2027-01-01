"""Interleave fresh processes, record raw timings, and compare unmodified grabs."""
from pathlib import Path
from statistics import median
import json,sys,subprocess,os
from PIL import Image,ImageChops
here=Path(__file__).resolve().parent
qa=here.parent/'build/qa'
out=qa/'measurements.json'
pages = ("0","1","2","3","4","5","artist","album","loaded","paused","search","settings","wide","settings1","settings2","settings3","libraryMenu","queueMenu","scroll","saveDialog","tooltip","artistMenu","albumMenu","playlistMenu","coverMenu")
def run(mode,full,hidpi=False):
    suffix='175' if hidpi else ''
    folder = qa/("previous" if mode=="previous" else ("old" if mode=="reference" else "new")+suffix)
    script = "reference" if mode=="reference" else "native"
    if full:
        for name in pages:
            (folder/(name+".png")).unlink(missing_ok=True)
    env=dict(os.environ,QT_FONT_DPI="96",QT_ENABLE_HIGHDPI_SCALING="0",
             QT_SCALE_FACTOR="1.75" if hidpi else "1")
    result=subprocess.run([sys.executable,here/(script+'.py')]+(['--previous'] if mode=='previous' else [])+(['full'] if full else [])+(['--hidpi'] if hidpi else []),
                          check=True,env=env,timeout=120,stdout=subprocess.PIPE)
    data=json.loads(result.stdout.splitlines()[-1])
    cache=json.loads((folder/"MusicPlayer"/"library_cache.json").read_text(encoding="utf8"))
    assert len(cache["tracks"])==240 and all(abs(t["mtime"]-os.path.getmtime(t["path"]))<1 for t in cache["tracks"])
    if data['count']!=240 or any(v is False for v in data.values()):
        raise RuntimeError(data)
    return data

def compare(suffix=""):
    results={}
    for name in pages:
        f=qa/('old'+suffix)/(name+".png")
        g=qa/('new'+suffix)/f.name
        a,b=[Image.open(p).convert("RGB") for p in (f,g)]
        assert a.size==b.size,(name,a.size,b.size)
        diff=ImageChops.difference(a,b)
        changed=sum(n for n,v in diff.getcolors(a.width*a.height) if v!=(0,0,0))
        results[f.name]=dict(size=a.size,changed=changed,box=diff.getbbox())
    return results

if __name__=='__main__':
    if '--hidpi' in sys.argv:
        (qa/'pixels-175.json').unlink(missing_ok=True)
        for mode in ('native','reference'):
            run(mode,False,True)
            run(mode,True,True)
        frames=compare('175')
        assert frames['0.png']['size']==(1720,1330)
        (qa/'pixels-175.json').write_text(json.dumps(frames,indent=2))
        print(frames)
        sys.exit(int(any(v["changed"] for v in frames.values())))
    resume='--resume' in sys.argv
    if resume:
        samples=json.loads(out.read_text())
        start=min(map(len,samples.values()))+1
    else:
        (qa/'run-notes.txt').unlink(missing_ok=True)
        if not '--keep-hidpi' in sys.argv:
            (qa/'pixels-175.json').unlink(missing_ok=True)
        samples={'reference':[],'native':[]}
        if '--previous' in sys.argv:
            samples['previous']=[]
        for name in ("old","new","previous"):
            if name != "previous" or name in samples:
                (qa/name/"MusicPlayer/library_cache.json").unlink(missing_ok=True)
        start=0
    for i in range(start,8):
        for mode in list(samples)[::1 if i%2==0 else -1]:
            if i and len(samples[mode])>=i: continue
            data=run(mode,i in (1,4,7))
            print(i,mode,round(data['startup']),flush=True)
            if i:samples[mode].append(data)
            out.write_text(json.dumps(samples,indent=2))
        if i in (1,4,7):
            frames=compare()
            (qa/f"pixels-{i}.json").write_text(json.dumps(frames,indent=2))
            print("RGB changes",i,{k:v["changed"] for k,v in frames.items() if v["changed"]},flush=True)
    summary={}
    for metric in ('startup','rss','discover','metadata','cover','load','save','scan','rescan','search','lrc','render'):
        a,b=[median(d[metric] for d in samples[mode] if metric in d) for mode in ("reference","native")]
        summary[metric]=[a,b,round((1-b/a)*100,2)]
    summary['screenshots']=compare()
    (qa/'summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)
    for i in (1,4,7):
        frames=json.loads((qa/f"pixels-{i}.json").read_text())
        if any(v["changed"] for v in frames.values()):
            sys.exit(f"Screenshot mismatch in round {i}")
