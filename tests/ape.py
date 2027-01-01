"""Build a single silent stereo frame for Monkey's Audio decoder tests."""
# Format references: FFmpeg libavformat/ape.c and libavcodec/apedec.c.
from pathlib import Path
from struct import pack
from subprocess import run
from zlib import crc32
from hashlib import md5

def generate(folder):
    folder.mkdir(exist_ok=True,parents=True)
    target=folder/'silence.ape'
    rate=44100
    pcm=bytes(rate*4)
    # APE v3.99 stereo silence flags. No residual samples are needed.
    frame=pack('<II',0x80000000 | (crc32(pcm)>>1),3)+bytes(16)
    header=pack('<HHIIIHHI',2000,32,73728,rate,1,16,2,rate)
    seek=pack('<I',52+len(header)+4)
    descriptor=pack('<4sHH7I',b'MAC ',3990,0,52,len(header),4,0,len(frame),0,0)
    target.write_bytes(descriptor+md5(frame+header+seek).digest()+header+seek+frame)
    decoded=run(['ffmpeg','-v','error','-xerror','-err_detect','crccheck','-i',target,
                 '-f','s16le','-'],capture_output=True)
    if decoded.returncode or decoded.stdout!=pcm:
        raise ValueError((decoded.stderr,len(decoded.stdout)))
    return target

if __name__=='__main__':
    print(generate(Path(__file__).resolve().parents[1]/'build/qa/ape'))
