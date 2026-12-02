import re, json, gzip
S=json.load(open('sky.json'))
def inner(f):
    s=open(f).read(); return s[s.index('<path'):s.rindex('</svg>')]
rgb=lambda c:'#%02X%02X%02X'%tuple(int(v) for v in c)
R=238
stops=[(0,(250,238,223)),(100,(250,237,220)),(150,(250,234,216)),(180,(249,231,212)),(200,(249,231,208)),(222,(248,229,205)),(227,(248,229,205)),(231,(250,235,215)),(236,(251,239,224)),(238,(252,240,226))]
defs='<radialGradient id="sun" cx="908" cy="289" r="%d" gradientUnits="userSpaceOnUse">'%R+''.join(f'<stop offset="{r_/R:.4f}" stop-color="{rgb(c)}"/>' for r_,c in stops)+'</radialGradient>'
clouds=''
for i,c in enumerate(S['clouds']):
    x0,y0,x1,y1=c['box']; pad=6
    defs+=f'<linearGradient id="cl{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{rgb(c["top"])}"/><stop offset="1" stop-color="{rgb(c["bot"])}"/></linearGradient>'
    d=re.findall(r'<path d="([^"]+)"',open(f'cloud{i+1}.svg').read())[0]
    clouds+=f'<path class="cloud" data-i="{i}" transform="translate({x0-pad} {y0-pad}) scale(.25)" d="{d}" fill="url(#cl{i})"/>'
sky_inner=f'<defs>{defs}</defs><rect width="1280" height="721" fill="#FCF0E2"/><circle cx="908" cy="289" r="{R}" fill="url(#sun)"/>'
open('S-sky.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 721">{sky_inner}</svg>')
open('S-clouds.json','w').write(json.dumps({'defs':''.join(re.findall(r'<linearGradient.*?</linearGradient>',defs)),'clouds':[c for c in re.findall(r'<path class="cloud".*?/>',clouds)],'boxes':[c['box'] for c in S['clouds']]}))
open('S-land.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2560 1442">{inner("T-land.svg")}</svg>')
open('S-branch.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2560 1442">{inner("brA.svg")}</svg>')
open('S-full.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 721">{sky_inner}{clouds}<g transform="scale(.5)">{inner("T-land.svg")}{inner("brA.svg")}</g></svg>')
for f in ['S-sky.svg','S-land.svg','S-branch.svg']:
    b=open(f,'rb').read(); print(f,len(b)//1024,'kb gz',len(gzip.compress(b))//1024)
