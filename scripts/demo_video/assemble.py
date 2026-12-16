"""Assemble actual chapter footage, measured voice timing and playable masters."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import wave

from narration import HERE,chapters

ROOT=HERE.parents[1]
SIZE='1440x810'
NAMES={'full':'ACTOVYN-full-walkthrough','short':'ACTOVYN-product-showcase'}
SHOWCASE_WINDOWS={
    'intro': (.65,14),
    'workspace': (7,23),
    'documents': (6,20),
    'agent': (6,17.5),
    'screen': (2,14),
    'artifact': (5,21),
    'finish': (4,16),
}


def ffmpeg_path(path=None):
    if path:
        return str(Path(path).resolve())
    if shutil.which('ffmpeg'):
        return shutil.which('ffmpeg')
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def duration(log):
    time=re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)',log)
    if not time:
        raise ValueError(f'No media duration: {log[-500:]}')
    hour,minute,second=map(float,time.groups())
    return hour*3600+minute*60+second


def inspect(binary,path):
    probe=subprocess.run([binary,'-hide_banner','-i',str(path)],capture_output=True,text=True)
    log=probe.stderr
    video=next(line for line in log.splitlines() if 'Video:' in line)
    audio=next((line for line in log.splitlines() if 'Audio:' in line),None)
    return {'seconds':duration(log),'video':video.strip(),'audio':audio.strip() if audio else None}


def run(ff,cwd,*options):
    subprocess.run([ff,'-nostdin','-hide_banner','-loglevel','error','-y',*map(str,options)],
                   check=True,cwd=cwd)


def stamp(value,is_srt=False):
    milliseconds=round(value*1000)
    seconds,millis=divmod(milliseconds,1000)
    hours,remainder=divmod(seconds,3600)
    minutes,seconds=divmod(remainder,60)
    separator=',' if is_srt else '.'
    return f'{hours:02}:{minutes:02}:{seconds:02}{separator}{millis:03}'


def combine_voice(folder,clips,target):
    samples=0
    cues=[]
    with wave.open(str(target),'wb') as mixed:
        mixed.setparams((1,2,16000,0,'NONE','not compressed'))
        for file,line in clips:
            with wave.open(str(folder/file),'rb') as voice:
                assert (voice.getnchannels(),voice.getsampwidth(),voice.getframerate())==(1,2,16000)
                first=samples/16000
                data=voice.readframes(voice.getnframes())
            mixed.writeframes(data)
            samples+=len(data)//2
            cues.append((first,samples/16000,line))
            mixed.writeframes(b'\0'*7680)
            samples+=3840
    return samples/16000,cues


def sidecar(path,cues,srt):
    lines=[] if srt else ['WEBVTT','']
    for index,(start,end,line) in enumerate(cues,1):
        if srt: lines.append(str(index))
        lines.extend((f'{stamp(start,srt)} --> {stamp(end,srt)}',line,''))
    path.write_text('\n'.join(lines),encoding='utf-8')


def assemble(out,ff,webm,destination=None):
    final=destination or out/'final'
    final.mkdir(exist_ok=False)
    work=out/'render'
    work.mkdir(exist_ok=True)
    shutil.copyfile(ROOT/'frontend/public/fonts/inter.ttf',work/'inter.ttf')
    short=json.loads((HERE/'showcase.json').read_text(encoding='utf-8'))
    all_meta={}
    for mode,name in NAMES.items():
        running_time=0
        cues=[]
        timeline=[]
        segments=[]
        for index,spec in enumerate(chapters(),1):
            if mode=='short' and not spec['short']:
                continue
            key=spec['id']
            clips=([(f'short-{key}.wav',short[key])] if mode=='short' else
                   [(f'{key}-{i}.wav',line) for i,line in enumerate(spec['lines'])])
            voice=work/f'{mode}-{key}.wav'
            speech,local_cues=combine_voice(out/'narration',clips,voice)
            length=max(spec['short' if mode=='short' else 'seconds'],speech+.6)
            frames=int(length*30+.9999)
            length=frames/30
            source=out/'raw'/f'{key}.webm'
            footage=inspect(ff,source)['seconds']
            # Cut the initial unpainted browser frames. Fit the real interaction to the chapter.
            start,end=SHOWCASE_WINDOWS[key] if mode=='short' else (.65,footage)
            skip=min(start,max(0,footage-1))
            span=min(footage,end)-skip
            factor=max(.35,min(1.55,(length-.3)/max(1,span)))
            (work/'title.txt').write_text(spec['title'],encoding='utf-8')
            segment=f'{mode}-{index:02}.mp4'
            filters=(f'setpts={factor:.7f}*(PTS-STARTPTS),fps=30,tpad=stop_mode=clone:stop_duration={length},'
                     'drawtext=fontfile=inter.ttf:textfile=title.txt:fontsize=19:fontcolor=0xd9f5fa:'
                     'box=1:boxcolor=0x0d151e@0.94:boxborderw=9:x=w-tw-28:y=h-42')
            run(ff,work,'-ss',skip,'-t',span,'-i',source,'-i',voice,'-vf',filters,
                '-af','apad,loudnorm=I=-18:TP=-2:LRA=7','-frames:v',frames,'-t',f'{length:.6f}',
                '-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p',
                '-c:a','aac','-ar','48000','-ac','1','-b:a','96k','-threads','4',segment)
            segments.append(f"file '{segment}'")
            cues.extend((running_time+a,running_time+b,line) for a,b,line in local_cues)
            timeline.append({'title':spec['title'],'start':round(running_time,3),'end':round(running_time+length,3),
                             'recordedSeconds':footage})
            running_time+=length
            print(f'Encoded {mode} {key}',flush=True)
        index_file=work/f'{mode}.txt'
        index_file.write_text('\n'.join(segments)+'\n',encoding='ascii')
        target=final/f'{name}.mp4'
        run(ff,work,'-f','concat','-safe','0','-i',index_file,'-c','copy','-movflags','+faststart',target)
        if webm:
            run(ff,work,'-i',target,'-c:v','libvpx-vp9','-b:v','0','-crf','32','-deadline','realtime',
                '-cpu-used','5','-row-mt','1','-threads','4','-c:a','libopus',final/f'{name}.webm')
        for suffix in ('vtt','srt'):
            sidecar(final/f'{name}.{suffix}',cues,suffix=='srt')
        streams=inspect(ff,target)
        assert abs(streams['seconds']-running_time)<1,(streams,running_time)
        assert SIZE in streams['video'] and '30 fps' in streams['video'] and 'h264' in streams['video']
        assert streams['audio'] and 'aac' in streams['audio']
        assert (300<=streams['seconds']<=480) if mode=='full' else (60<=streams['seconds']<=90)
        all_meta[mode]={'file':target.name,'bytes':target.stat().st_size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
                        **streams,'chapters':timeline,'captionCues':len(cues),'captionEnd':round(cues[-1][1],3)}
    run(ff,work,'-ss','5','-i',out/'raw/intro.webm','-frames:v','1',final/'ACTOVYN-demo-poster.webp')
    (final/'video-validation.json').write_text(json.dumps(all_meta,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--ffmpeg')
    parser.add_argument('--final',type=Path,help='New destination for the assembled masters')
    parser.add_argument('--webm',action='store_true')
    args=parser.parse_args()
    assemble(args.out.resolve(),ffmpeg_path(args.ffmpeg),args.webm,args.final.resolve() if args.final else None)
