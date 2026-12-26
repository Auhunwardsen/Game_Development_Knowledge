import numpy as np
from PIL import Image
def over(p,bg): 
    a=Image.open(p);b=Image.new('RGBA',a.size,bg);b.alpha_composite(a);return b.convert('RGB')
W=Image.new('RGB',(1552,1300));W.paste(over('explosion.png',(70,80,95,255)),(0,0));W.paste(over('explosion.png',(200,200,200,255)),(780,0))
W.paste(over('telegraph.png',(60,70,50,255)),(0,775));W.paste(over('telegraph.png',(205,200,185,255)),(520,775));W.paste(Image.open('material.png'),(0,1040));W.save('/tmp/agents/45135a/_view.png')
