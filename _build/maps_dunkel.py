"""Recolours the light OpenStreetMap sheets (assets/maps/*.svg) into the brown theme. Run once per freshly drawn sheet."""
import re, pathlib, sys
M = {'F3E7D3':'3F2816','EFE2CB':'46301D','E6D4B8':'46301D','DDD7B6':'4A3B22','D9D3AF':'4A3B22','DCC6A3':'523620',
     'BFCBC4':'2B2A27','A9B8B1':'55564F','FFFBF4':'6B4B30','FBF5EB':'6B4B30','FFF7EE':'F2F0E6','D3BC98':'2A180C',
     'CDB590':'2A180C','B89A71':'8A6B4C','9C8466':'8A6B4C','B4592A':'F2F0E6','3A2116':'000000'}
for f in pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'assets/maps').glob('*.svg'):
    s = f.read_text()
    s = re.sub(r'#([0-9A-Fa-f]{6})\b', lambda m: '#' + M.get(m.group(1).upper(), m.group(1)), s)
    f.write_text(s)
