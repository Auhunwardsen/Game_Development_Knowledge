from PIL import Image
def bg(f,c):
    i=Image.open(f);b=Image.new('RGBA',i.size,c);b.alpha_composite(i);return b.convert('RGB')
a=bg('explosion.png',(70,95,120,255));m=Image.open('material.png').resize((1536,384),0)
W=Image.new('RGB',(1536,1160));W.paste(a,(0,0));W.paste(bg('telegraph.png',(120,115,100,255)),(780,0));W.paste(bg('telegraph.png',(230,230,230,255)),(780,260));W.paste(m,(0,772));W.save('view.png')
