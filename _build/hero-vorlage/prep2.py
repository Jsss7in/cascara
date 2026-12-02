import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
plate=np.asarray(Image.open('plate.webp').convert('RGB')).astype(np.float32)
H,W,_=plate.shape
land=np.asarray(Image.open('p-land.webp').convert('RGBA')).astype(np.float32)
img=plate.copy()
y0=447; bx0,bx1,by0,by1=540,740,640,700
a=land[by0-y0:by1-y0,bx0:bx1,3:4]/255
img[by0:by1,bx0:bx1]=img[by0:by1,bx0:bx1]*(1-a)+land[by0-y0:by1-y0,bx0:bx1,:3]*a
r,g,b=img[...,0],img[...,1],img[...,2]; lum=.299*r+.587*g+.114*b
yy,xx=np.mgrid[0:H,0:W]
ell=lambda cx,cy,rx,ry:((xx-cx)/rx)**2+((yy-cy)/ry)**2<=1
R=(xx>=655)&(yy>=150)&(yy<=585)
red=((r-g)>50)&(r>120)
cher=(ell(885,285,70,84)|ell(940,377,35,35))&(red|(lum<200)|((r-b)>40)&(ell(885,285,62,76)|ell(940,377,30,30)))
bl=(ell(1045,322,78,78)|ell(1190,395,60,60))&(b>=233)&((r-b)<=19)&(g>=236)
M0=R&((lum<150)|cher|bl|red)
M0=ndi.binary_closing(M0,iterations=2)
lab,n=ndi.label(M0); sizes=ndi.sum(M0,lab,range(1,n+1))
keep=np.isin(lab,[i+1 for i,s in enumerate(sizes) if s>=1500])
M=ndi.binary_fill_holes(keep)
Md=ndi.binary_dilation(M,iterations=2)
# birds and specks in the sky
B=np.zeros_like(M); B[148:174,766:818]=True; B[184:210,744:798]=True
sky_zone=(yy<470)
speck=sky_zone&(lum<238)&~Md
lab2,n2=ndi.label(speck); s2=ndi.sum(speck,lab2,range(1,n2+1))
small=np.isin(lab2,[i+1 for i,s in enumerate(s2) if s<=60])
fill=Md|(B&(lum<225))|small
fill=ndi.binary_dilation(fill,iterations=1)|Md
scx,scy,sr=908,289,232
d=np.hypot(xx-scx,yy-scy)
def fit(mask, order=1):
    xs_,ys_=xx[mask]/1000.,yy[mask]/1000.
    X=np.stack([np.ones_like(xs_),xs_,ys_],1)
    co=[np.linalg.lstsq(X,img[...,c][mask],rcond=None)[0] for c in range(3)]
    lo=np.percentile(img[mask],2,axis=0); hi=np.percentile(img[mask],98,axis=0)
    def ev(m):
        Z=np.stack([np.ones(m.sum()),xx[m]/1000.,yy[m]/1000.],1)
        return np.clip(np.stack([Z@c for c in co],1),lo,hi)
    return ev
clean=~ndi.binary_dilation(fill,iterations=4)
# clouds out of the fits
cloudish=np.zeros_like(fill)
for (x0,y0_,x1,y1) in [(18,136,200,216),(428,92,684,186),(472,420,698,502),(1100,86,1280,156)]: cloudish[y0_:y1,x0:x1]=True
sunfit=fit(clean&(d<sr-4)&(yy<440)&~cloudish)
skyfit=fit(clean&(d>sr+6)&(yy<430)&~cloudish)
out=img.copy()
# far-hill crest per column, interpolated under the branch
bg_lum=lum
crest=np.full(W,np.nan)
for x in range(W):
    col=(~fill[440:600,x])
    ys=np.arange(440,600)
    sky_l=252*.299+240*.587+226*.114
    c=np.where(col&(bg_lum[440:600,x]<sky_l-5))[0]
    if len(c) and (~fill[440:ys[c[0]]+1,x]).all(): crest[x]=ys[c[0]]
xs=np.arange(W); ok=~np.isnan(crest)
crest=np.interp(xs,xs[ok],crest[ok])
upper=fill&(yy<crest[None,:].repeat(H,0))
ins=upper&(d<sr); outs=upper&(d>=sr)
out[ins]=sunfit(ins); out[outs]=skyfit(outs)
# soft sun rim where the fill meets it
low=(fill&~upper).astype(np.uint8)*255
o8=np.clip(out,0,255).astype(np.uint8)
o8=cv2.inpaint(o8,low,7,cv2.INPAINT_TELEA)
Image.fromarray(o8).save('bg-clean.png')
alpha=(M*255).astype(np.uint8)
Image.fromarray(np.dstack([np.clip(plate,0,255).astype(np.uint8),alpha]),'RGBA').save('branch.png')
b2=Image.open('branch.png'); bgc=Image.new('RGBA',b2.size,(120,170,220,255)); bgc.alpha_composite(b2); bgc.convert('RGB').save('branch-check.png')
print('ok', M.sum())
