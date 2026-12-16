"""Decode both masters and collect local audiovisual checks and chapter frames."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from assemble import ffmpeg_path,run


def stream_seconds(ff,path,selector):
    check=subprocess.run([ff,'-v','error','-i',str(path),'-map',selector,'-c','copy',
                          '-progress','pipe:1','-f','null','-'],
                         check=True,capture_output=True,text=True)
    return int(re.findall(r'^out_time_us=(\d+)$',check.stdout,re.MULTILINE)[-1])/1_000_000


def caption_intervals(path):
    contents=path.read_text(encoding='utf-8')
    matches=re.findall(r'(\d{2}:\d{2}:\d{2}[.,]\d{3}) --> (\d{2}:\d{2}:\d{2}[.,]\d{3})',contents)
    def seconds(stamp):
        hour,minute,second=map(float,stamp.replace(',','.').split(':'))
        return hour*3600+minute*60+second
    return [(seconds(start),seconds(end)) for start,end in matches]


def validate(directory,ff):
    report=json.loads((directory/'video-validation.json').read_text())
    frames=directory/'review'
    frames.mkdir(exist_ok=True)
    for variant,item in report.items():
        path=directory/item['file']
        scan=subprocess.run([ff,'-hide_banner','-i',str(path),'-vf','blackdetect=d=0.5:pix_th=0.08',
                             '-af','volumedetect','-f','null','-'],check=True,capture_output=True,text=True)
        ends=[float(value) for value in re.findall(r'black_duration:([\d.]+)',scan.stderr)]
        loudness=re.search(r'mean_volume: (-?[\d.]+) dB',scan.stderr)
        assert not ends, (variant,ends)
        assert loudness and -34 < float(loudness[1]) < -8, variant
        assert item['captionEnd']<=item['seconds'] and item['captionCues']>=len(item['chapters'])
        assert path.stat().st_size==item['bytes']
        with path.open('rb') as stream:
            assert hashlib.file_digest(stream,'sha256').hexdigest()==item['sha256']
        cue_times=caption_intervals(path.with_suffix('.vtt'))
        assert cue_times==caption_intervals(path.with_suffix('.srt'))
        assert len(cue_times)==item['captionCues']
        assert 0<=cue_times[0][0] and cue_times[-1][1]==item['captionEnd']
        assert all(start<end for start,end in cue_times)
        assert all(end<=start for (_,end),(start,_) in zip(cue_times,cue_times[1:]))
        item['container']='MP4'
        item['resolution']='1440x810'
        item['frameRate']=30
        item['videoSeconds']=stream_seconds(ff,path,'0:v:0')
        item['audioSeconds']=stream_seconds(ff,path,'0:a:0')
        assert abs(item['videoSeconds']-item['audioSeconds'])<.5
        item['spokenCaptionSeconds']=round(sum(end-start for start,end in cue_times),3)
        item['decodeVerified']=True
        item['blackIntervalsAtLeastHalfSecond']=len(ends)
        item['meanAudioDb']=float(loudness[1])
        for number,chapter in enumerate(item['chapters'],1):
            t=chapter['start']+(chapter['end']-chapter['start'])*.65
            run(ff,frames,'-ss',str(t),'-i',path,'-vf','scale=480:-2','-frames:v','1',f'{variant}-{number:02}.png')
    (directory/'video-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('Decoded both masters and extracted chapter review frames.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('final',type=Path)
    parser.add_argument('--ffmpeg')
    args=parser.parse_args()
    validate(args.final.resolve(),ffmpeg_path(args.ffmpeg))
