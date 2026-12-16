"""Generate original OCR fixtures with Windows fonts, without shipping fonts."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2]/'test-output'/'part-07a'/'fixtures'


def build():
    OUT.mkdir(parents=True,exist_ok=True)
    fonts = Path('C:/Windows/Fonts')
    english = ImageFont.truetype(str(fonts/'arial.ttf'),36)
    screen = Image.new('RGB',(1100,610),'white')
    draw = ImageDraw.Draw(screen)
    draw.text((50,50),'Dispatch Console',font=english,fill='black')
    draw.text((50,155),'Error: Connection timeout',font=english,fill='black')
    draw.text((50,240),'Archive cutoff: Tuesday at 15:30',font=english,fill='black')
    draw.text((50,340),'Private marker: NEBULA729',font=english,fill='black')
    screen.save(OUT/'screen.png')
    ImageDraw.Draw(screen).rectangle((0,300,1099,609),fill='white')
    screen.save(OUT/'scanned-dispatch.pdf',format='PDF',resolution=130)


if __name__ == '__main__':
    build()
