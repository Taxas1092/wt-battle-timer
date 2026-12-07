from pathlib import Path
from PIL import Image, ImageDraw
def make(size):
    image=Image.new("RGBA",(size,size),"#181a1f");d=ImageDraw.Draw(image);s=size/64
    d.ellipse(tuple(round(x*s) for x in (7,7,57,57)),outline="#65d6a6",width=max(1,round(5*s)))
    d.line(tuple(round(x*s) for x in (32,15,32,33)),fill="#f5f7fa",width=max(1,round(4*s)));d.line(tuple(round(x*s) for x in (32,33,44,40)),fill="#f5f7fa",width=max(1,round(4*s)))
    return image
sizes=(16,20,24,32,48,64,128,256); images=[make(s) for s in sizes]
images[-1].save(Path(__file__).with_name("icon.ico"),format="ICO",sizes=[(s,s) for s in sizes],append_images=images[:-1])
