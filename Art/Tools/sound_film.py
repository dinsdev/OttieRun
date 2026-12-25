# /// script
# dependencies = ["pillow","numpy","scipy"]
# ///
"""uv run sound_film.py <pictures> <film.mp4>: join what Save_the_sound recorded, with a label for each vibration, and a name for each sound that is heard alone."""
import subprocess, sys
import numpy as np
from scipy.io import wavfile
from PIL import Image, ImageDraw, ImageFont
d, out = sys.argv[1:3]
wavfile.write(f'{d}/sound.wav', 48000, np.fromfile(f'{d}/sound.f32', '<f4').reshape(-1, 2))
args, chain, last = [], '', '0:v'
long={'Tap':.6,'Thud':.6,'Crash':.8,'Purr':1.5,'Pats':.8,'Pass':.7}
words={'Tap':'light tap','Thud':'thud','Crash':'heavy thud','Purr':'purr','Pats':'two soft pats','Pass':'faint rumble'}
f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf',26)
for name,w in words.items():
    im=Image.new('RGBA',(420,56)); g=ImageDraw.Draw(im); t=f'Vibration: {w}'; n=g.textlength(t,font=f)
    g.rounded_rectangle((210-n/2-20,4,210+n/2+20,52),24,fill=(25,18,12,175)); g.text((210-n/2,12),t,font=f,fill=(255,250,235,255)); im.save(f'{d}/{name}.png')
    args+=['-loop','1','-i',f'{d}/{name}.png']
rows=[l.split(',') for l in open(f'{d}/heard.csv').read().splitlines()]; stops=[float(a) for a,b in rows if b[0]=='#' or b=='end']; feels=[(float(a),b[1:-1]) for a,b in rows if b[0]=='[']
for i,name in enumerate(words):
    spans=[]
    for k,(t,b) in enumerate(feels):
        if b!=name: continue
        end=t+long[b]
        if k+1<len(feels): end=min(end,feels[k+1][0])
        end=min([end]+[s-.02 for s in stops if s>t])
        spans.append(f'between(t,{t:.2f},{end:.2f})')
    if not spans: spans=['0']
    chain+=f"[{last}][{i+2}:v]overlay=(W-w)/2:H-h-70:enable='{'+'.join(spans)}'[v{i}];"; last=f'v{i}'
names=[(float(a),b) for a,b in (l.split(',') for l in open(f'{d}/heard.csv').read().splitlines()) if b[0]=='#' or b=='end']
for i,(t,name) in enumerate(names):
    if name=='end': continue
    im=Image.new('RGBA',(640,120)); g=ImageDraw.Draw(im); g.rounded_rectangle((0,0,639,119),30,fill=(25,18,12,190))
    g.text((320,38),'Heard alone, without music',font=f,fill=(230,215,190,255),anchor='mm')
    g.text((320,80),name[1:],font=ImageFont.truetype(f.path,36),fill=(255,250,235,255),anchor='mm'); im.save(f'{d}/name{i}.png')
    k=len(args)//4+2; args+=['-loop','1','-i',f'{d}/name{i}.png']
    chain+=f"[{last}][{k}:v]overlay=(W-w)/2:H*0.2:enable='between(t,{t:.2f},{names[i+1][0]-.02:.2f})'[n{i}];"; last=f'n{i}'
subprocess.run(['ffmpeg','-v','error','-y','-framerate','30','-start_number','0','-i',f'{d}/%04d.jpg','-i',f'{d}/sound.wav',*args,'-filter_complex',chain.rstrip(';'),'-map',f'[{last}]','-map','1:a','-t',f'{names[-1][0]-.05:.2f}','-c:v','libx264','-crf','28','-preset','slow','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart',out],check=True)
