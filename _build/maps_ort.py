# The aerial picture of the place where one can buy our syrup and bring bottles back (content.py PLACE_MAP):
# SWISSIMAGE by swisstopo (free to use with the source named: "© swisstopo"), fetched once as tiles and kept as one
# picture in assets/maps/, so the page loads no map service and nothing tracks a visitor. The page sets its own
# marker over it.
# Two pictures: the wide one of Freiburg and Düdingen (PLACE_REGION) and the close one of the place (PLACE_MAP).
#   _dev/venv/bin/python _build/maps_ort.py   (needs Pillow and cwebp; draws assets/maps/<file>.webp, 2000 × 1000)
import io, math, pathlib, subprocess, sys, tempfile, urllib.request
from PIL import Image
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from content import PLACE_MAP, PLACE_REGION

T = 256
for M in (PLACE_REGION, PLACE_MAP):
  Z = M.get('zoom', 18)
  (lat, lon), metres = M['center'], M['metres']
  n = 2 ** Z
  px = lambda la, lo: ((lo + 180) / 360 * n * T, (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n * T)
  cx, cy = px(lat, lon)
  w = metres / (40075016.686 * math.cos(math.radians(lat)) / (n * T))   # the picture's width in tile pixels
  x0, y0, x1, y1 = cx - w / 2, cy - w / 4, cx + w / 2, cy + w / 4
  sheet = Image.new('RGB', (int(x1 // T - x0 // T + 1) * T, int(y1 // T - y0 // T + 1) * T))
  for tx in range(int(x0 // T), int(x1 // T) + 1):
      for ty in range(int(y0 // T), int(y1 // T) + 1):
          url = f'https://wmts.geo.admin.ch/1.0.0/ch.swisstopo.swissimage/default/current/3857/{Z}/{tx}/{ty}.jpeg'
          tile = Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'map-build'}), timeout=60).read()))
          sheet.paste(tile, ((tx - int(x0 // T)) * T, (ty - int(y0 // T)) * T))
  ox, oy = x0 - (x0 // T) * T, y0 - (y0 // T) * T
  out = sheet.crop((round(ox), round(oy), round(ox + w), round(oy + w / 2))).resize((2000, 1000), Image.LANCZOS)
  with tempfile.NamedTemporaryFile(suffix='.png') as f:
      out.save(f.name)
      subprocess.run(['cwebp', '-quiet', '-q', '78', f.name, '-o', str(HERE.parent / 'assets' / 'maps' / f"{M['file']}.webp")], check=True)
  print(M['file'], out.size)
