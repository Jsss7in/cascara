import numpy as np, json
from PIL import Image
from scipy import ndimage as ndi
img=np.asarray(Image.open('bg-clean.png').convert('RGB')).astype(np.float32)
H,W,_=img.shape; r,g,b=img[...,0],img[...,1],img[...,2]; lum=.299*r+.587*g+.114*b
yy,xx=np.mgrid[0:H,0:W]
sky=np.array([252,240,226.]); skyl=sky@[.299,.587,.114]
# the land: below the far hills' crest, per column
crest=np.zeros(W)
cl3=(yy>=416)&(yy<=506)&(xx>=468)&(xx<=702)
lum2=np.where(cl3,skyl,lum)
for x in range(W):
    c=np.where(lum2[430:640,x]<skyl-4.5)[0]
    crest[x]=430+c[0] if len(c) else 640
crest=ndi.median_filter(crest,9)
landm=yy>=crest[None,:]-1
landm=ndi.binary_dilation(landm,iterations=1)
a=(landm*255).astype(np.uint8)
Image.fromarray(np.dstack([img.astype(np.uint8),a]),'RGBA').save('land.png')
# the sun: radial profile from the clean picture (outside clouds and land)
scx,scy,sr=908,289,232
d=np.hypot(xx-scx,yy-scy)
clouds=[(18,136,200,216),(428,92,684,186),(472,420,698,502),(1100,86,1280,156)]
cm=np.zeros((H,W),bool)
for x0,y0,x1,y1 in clouds: cm[y0:y1,x0:x1]=True
use=(~cm)&(yy<crest[None,:]-6)
prof=[]
for i in range(0,sr+20,4):
    m=use&(np.abs(d-i)<2)
    prof.append([i]+(np.median(img[m],0).round().tolist() if m.sum()>30 else [None]*3))
print('sun profile', [p for p in prof if p[1] is not None][::4])
# the sun's edge: where the colour jumps
# clouds: each a mask of what differs from the sky around it
cl=[]
for i,(x0,y0,x1,y1) in enumerate(clouds):
    sub=img[y0:y1,x0:x1]; sl=lum[y0:y1,x0:x1]
    bgc=np.median(np.concatenate([sub[0],sub[-1],sub[:,0],sub[:,-1]]),0)
    diff=np.abs(sub-bgc).sum(2)
    m=diff>5; m=ndi.binary_closing(m,iterations=2); m=ndi.binary_fill_holes(m); m=ndi.binary_opening(m,iterations=1)
    lab,n=ndi.label(m); 
    if n: m=lab==(np.argmax(ndi.sum(m,lab,range(1,n+1)))+1)
    ys=np.where(m.any(1))[0]
    top=np.median(sub[m & (np.arange(sub.shape[0])[:,None]<ys[0]+(ys[-1]-ys[0])*.35)],0)
    bot=np.median(sub[m & (np.arange(sub.shape[0])[:,None]>ys[0]+(ys[-1]-ys[0])*.7)],0)
    mi=(ndi.gaussian_filter(m.astype(np.float32),1.0)*255).astype(np.uint8)
    big=Image.fromarray(255-mi).resize(((x1-x0)*4,(y1-y0)*4),Image.LANCZOS)
    big.save(f'cloud{i+1}.png')
    cl.append(dict(box=[x0,y0,x1,y1],top=top.round().tolist(),bot=bot.round().tolist(),bg=bgc.round().tolist()))
json.dump(dict(sun=dict(c=[scx,scy],r=sr,prof=prof),clouds=cl,sky=sky.tolist()),open('sky.json','w'))
print(json.dumps(cl))
