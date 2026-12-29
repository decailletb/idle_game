"""Pack the game's 3D pictograms into one colour web font (sbix bitmaps).

Every emoji found in src/ comes from Microsoft's Fluent Emoji 3D set (MIT,
npm @lobehub/fluent-emoji-3d); the game's own items are Cycles renders made by
art/blender/icons.py and get private-use code points. Being a font, the
pictograms work everywhere text does: buttons, toasts, <select> options.

  python art/build_emoji_font.py <fluent assets dir> <item renders dir>
  -> src/assets/emoji/emoji3d.woff2, src/assets/emoji/glyphs.json, src/ui/emoji3d.css
Needs: fonttools brotli pillow imagequant
"""
import sys, os, re, glob, io, json
from PIL import Image
import imagequant
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import newTable
from fontTools.ttLib.tables.sbixStrike import Strike
from fontTools.ttLib.tables.sbixGlyph import Glyph

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLUENT, ITEMS = sys.argv[1:3]
OUT = os.path.join(ROOT, 'src/assets/emoji')
os.makedirs(OUT, exist_ok=True)
PX, PPEM, UPM = 128, 108, 1024
ADV = int(UPM * 1.24)
# icons drawn from plain emoji by src/ui/icons.ts, on top of those in the code
EXTRA = '🗺💼👥🏢⚙📊🚀💵📈📉⏰⚡✅⭐🤝👋🎓🎲📣✏🏗🔒🔊🔇✨⏩📤📥🗑🎯💎🎨📝🔌💳🔄🔍📱☁🤖👛🥽🧠'
RX = re.compile('[\U0001F1E6-\U0001F1FF]{2}|[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u23E9-\u23FF\u231A\u231B\u2194-\u21AA\u25B6\u25C0]\uFE0F?(?:\u200D[\U0001F300-\U0001FAFF\u2600-\u27BF]\uFE0F?)*')

seqs = {}
for f in glob.glob(ROOT + '/src/**/*.ts', recursive=True):
    for e in RX.findall(open(f, encoding='utf8').read()):
        seqs[e.replace('\uFE0F', '')] = 1
for e in EXTRA:
    seqs[e] = 1


def fluent(e):
    cp = ['%x' % ord(c) for c in e]
    for k in ('-'.join(cp), '-'.join(cp) + '-fe0f', cp[0] + '-fe0f' + ''.join('-' + c for c in cp[1:])):
        p = f'{FLUENT}/{k}.webp'
        if os.path.exists(p):
            return Image.open(p).convert('RGBA')


def png(im, pad=.02):
    box = im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
    im = im.crop(box)
    k = PX * (1 - pad) / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    c = Image.new('RGBA', (PX, PX))
    c.paste(im, ((PX - im.width) // 2, (PX - im.height) // 2))
    b = io.BytesIO()
    imagequant.quantize_pil_image(c, dithering_level=.7, max_colors=200, min_quality=0, max_quality=92).save(b, 'PNG', optimize=True)
    return b.getvalue()


glyphs, cmap, ligs, pua = {}, {}, [], {}
for e in sorted(seqs):
    im = fluent(e)
    if im is None:
        print('no 3D art for', e, 'x'.join('%x' % ord(c) for c in e))
        continue
    n = 'u' + '_'.join('%X' % ord(c) for c in e)
    glyphs[n] = png(im)
    if len(e) == 1:
        cmap[ord(e)] = n
    else:
        ligs.append((e, n))
for i, p in enumerate(sorted(glob.glob(ITEMS + '/*.png'))):
    k = os.path.basename(p)[:-4]
    if re.match(r'player|gabriel|app', k):
        continue
    glyphs['i_' + k] = png(Image.open(p).convert('RGBA'))
    cmap[0xE100 + i] = 'i_' + k
    pua[k] = chr(0xE100 + i)

blank = ['.notdef', 'zwj', 'vs16']
cmap.update({0x200D: 'zwj', 0xFE0F: 'vs16'})
for e, _ in ligs:
    for c in e:
        if ord(c) not in cmap:
            cmap[ord(c)] = 'c%X' % ord(c)
            blank.append('c%X' % ord(c))
order = blank + sorted(glyphs)

fb = FontBuilder(UPM, isTTF=True)
fb.setupGlyphOrder(order)
fb.setupCharacterMap(cmap)
DESC = -int(UPM * .185)
SIZE = int(UPM * PX / PPEM)


def outline(real):
    pen = TTGlyphPen(None)
    if real:  # zero-area contour: gives the bitmap's bounding box, never shows
        pen.moveTo((0, DESC))
        pen.lineTo((SIZE, DESC + SIZE))
        pen.lineTo((SIZE // 2, DESC + SIZE // 2))
        pen.closePath()
    return pen.glyph()


fb.setupGlyf({n: outline(n in glyphs) for n in order})
fb.setupHorizontalMetrics({n: (ADV if n in glyphs else 0, 0) for n in order})
fb.setupHorizontalHeader(ascent=int(UPM * .95), descent=-int(UPM * .25))
fb.setupNameTable(dict(familyName='Emoji 3D', styleName='Regular', copyright='Fluent Emoji (c) Microsoft, MIT licence; game items (c) Idle Silicon Valley'))
fb.setupOS2(sTypoAscender=int(UPM * .95), sTypoDescender=-int(UPM * .25), usWinAscent=UPM, usWinDescent=300)
fb.setupPost()
rules = []
for e, n in ligs:
    base = [cmap[ord(c)] for c in e]
    rules.append(f"sub {' '.join(base)} by {n};")
for u, n in list(cmap.items()):
    if n in glyphs and u < 0xE000 or u > 0xF900 and n in glyphs:
        rules.append(f'sub {n} vs16 by {n};')
addOpenTypeFeaturesFromString(fb.font, 'languagesystem DFLT dflt; languagesystem latn dflt; feature ccmp {\n' + '\n'.join(sorted(rules, key=lambda r: -r.count(' '))) + '\n} ccmp;')
sb = newTable('sbix')
sb.version, sb.flags, sb.strikes = 1, 1, {}
st = Strike(ppem=PPEM, resolution=72)
for n in order:
    st.glyphs[n] = Glyph(glyphName=n, graphicType='png ', imageData=glyphs[n], originOffsetX=round((ADV - SIZE) / 2 / UPM * PPEM), originOffsetY=round(DESC / UPM * PPEM)) if n in glyphs else Glyph(glyphName=n)
sb.strikes[PPEM] = st
fb.font['sbix'] = sb
fb.font.flavor = 'woff2'
fb.save(OUT + '/emoji3d.woff2')
json.dump(pua, open(OUT + '/glyphs.json', 'w'), indent=1, ensure_ascii=True)
rng = ','.join('U+%X' % u for u in sorted(cmap))
open(ROOT + '/src/ui/emoji3d.css', 'w').write(f"""/* Generated by art/build_emoji_font.py — do not edit. */
@font-face {{
  font-family: 'Emoji 3D';
  src: url('../assets/emoji/emoji3d.woff2') format('woff2');
  font-display: block;
  unicode-range: {rng};
}}
""")
print(len(glyphs), 'glyphs', os.path.getsize(OUT + '/emoji3d.woff2') // 1024, 'KB')
