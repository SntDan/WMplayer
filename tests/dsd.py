"""Generate two seconds of silent stereo DSD64 for decoder checks."""
from pathlib import Path
from struct import pack

def generate(folder):
    rate=2822400
    folder.mkdir(parents=True,exist_ok=True)
    samples=rate*2
    block=4096
    audio=b'\x69'*(((samples//8+block-1)//block)*block*2)
    fmt=pack('<4sQ6IQ2I',b'fmt ',52,1,0,2,2,rate,1,samples,block,0)
    header=pack('<4sQQQ',b'DSD ',28,len(audio)+92,0)
    (folder/'test.dsf').write_bytes(header+fmt+pack('<4sQ',b'data',len(audio)+12)+audio)
    def chunk(name,data):
        return name+pack('>Q',len(data))+data+bytes(len(data)%2)
    props=(b'SND '+chunk(b'FS  ',pack('>I',rate))+chunk(b'CHNL',b'\0\2SLFTSRGT')
           +chunk(b'CMPR',b'DSD \x0enot compressed'))
    dff=b'DSD '+chunk(b'FVER',b'\1\5\0\0')+chunk(b'PROP',props)+chunk(b'DSD ',b'\x96'*(samples//4))
    (folder/'test.dff').write_bytes(chunk(b'FRM8',dff))

if __name__=='__main__':
    generate(Path(__file__).resolve().parents[1]/"build/qa/dsd")
