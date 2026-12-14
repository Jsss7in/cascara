// Our bottles since December 2026: a straight body on a thick glass foot, a round shoulder, a long neck, a plain
// aluminium cap. Both sizes measured on the maker's pictures (~/ClaudeC/cascara-quellen/flaschen-2026-12-14/glas-*.jpg):
// [height above the table, half width], in the picture's pixels; shape() turns them into the scene's units.
const PX = {
  500: {
    R: 206, H: 949, foot: 104, wall: 5, bore: 50, fill: 742, ring: 896,
    out: [[0, 150], [4, 172], [9, 190], [14, 198], [19, 202], [26, 205], [34, 206], [534, 206], [549, 204.5], [564, 202], [579, 198],
      [594, 192], [609, 184.5], [624, 174.5], [639, 162], [654, 146], [664, 131], [674, 112.5], [684, 93], [689, 84.5], [694, 78.5],
      [699, 74.5], [704, 72], [714, 70], [724, 68.5], [760, 67.5], [800, 66.5], [868, 66], [874, 67], [879, 70.5], [884, 72], [890, 72],
      [895, 70], [899, 63], [903, 60.5], [908, 60.5], [911, 63.5], [916, 63.5], [919, 60.5], [924, 60.5], [927, 63.5], [932, 63.5],
      [935, 60.5], [943, 60.5], [947, 58.5], [949, 55]],
    cap: [71, 72],            // the cap: half width, height; it stands on the ring
    turn: 1.763, mid: 322,    // the label (66 × 86 mm): how far round the body it reaches (radians), its middle
  },
  200: {
    R: 190, H: 899, foot: 92, wall: 5, bore: 58, fill: 700, ring: 838,
    out: [[0, 140], [4, 158], [9, 172], [14, 179], [19, 183], [24, 185.5], [29, 187], [39, 189], [52, 190], [470, 190], [494, 189],
      [509, 188], [524, 186], [539, 183], [554, 178], [569, 170], [584, 160], [599, 147], [614, 130], [624, 116], [634, 100],
      [639, 93.5], [644, 89.5], [654, 85], [664, 82], [674, 80], [689, 78.5], [740, 77.5], [806, 76], [812, 77.5], [818, 81.5],
      [824, 84.5], [831, 84.5], [836, 81], [840, 73.5], [845, 71.5], [851, 71.5], [855, 75.5], [861, 75.5], [865, 71.5], [871, 71.5],
      [875, 75.5], [881, 75.5], [885, 71.5], [892, 71.5], [897, 69], [899, 65]],
    cap: [82, 83],
    turn: 1.84, mid: 284,
  },
};

// a size in the scene's units: its body `radius` wide. `glass` is the profile for the lathe (the outside up to the lip,
// then down the bore of the neck), `syrup` the room inside (above the thick foot, up to where it is filled), the rest heights.
export function shape(ml, radius) {
  const p = PX[ml], k = radius / p.R, u = (v) => +(v * k).toFixed(4);
  const out = p.out.map(([y, r]) => [u(r), u(y)]);
  const neck = p.out.findIndex(([y, r]) => y > p.foot && r < p.R * .4);      // where the neck begins
  const glass = [[0, 0], ...out, [u(p.bore), u(p.H)], [u(p.bore + 2), u(p.out[neck][0] + 30)], [u(p.bore + 10), u(p.out[neck][0] - 4)]];
  // the syrup reaches the glass, as one sees it through the wall; in the neck it stands in the bore
  const nr = p.out[neck][1], inR = (r) => { const t = Math.min(1, Math.max(0, (r - nr - 6) / (p.R * .6 - nr - 6))); return (r - p.wall) * t + Math.min(r - p.wall, p.bore - 1) * (1 - t); };
  const inside = p.out.filter(([y]) => y > p.foot + 10 && y < p.fill).map(([y, r]) => [u(inR(r)), u(y)]);
  const w = p.R - p.wall;
  const syrup = [[0, u(p.foot)], [u(w - 12), u(p.foot)], [u(w - 3), u(p.foot + 4)], [u(w), u(p.foot + 12)], ...inside, [u(p.bore - 1), u(p.fill)]];
  const [cr, ch] = p.cap, c = (r, y) => [u(cr * r), u(ch * y)];
  // the cap: satin aluminium, a flat top with a soft shoulder, a fine bead at its foot
  const cap = [c(0, 1), c(.8, 1), c(.9, .985), c(.96, .95), c(.99, .9), c(1, .84), c(1, .1), c(.985, .085), c(1, .07), c(1, .012), c(.985, 0), c(.9, 0)];
  return { R: u(p.R), H: u(p.H), foot: u(p.foot), fill: u(p.fill), ring: u(p.ring), glass, syrup, cap,
    turn: p.turn, labelY: u(p.mid), labelH: u(p.turn * p.R * 86 / 66) };
}
