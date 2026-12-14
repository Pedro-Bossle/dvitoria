from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
f = TTFont('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
gs = f.getGlyphSet(); cmap = f.getBestCmap(); upm = f['head'].unitsPerEm; hm = f['hmtx']
def text_path(txt, x, y, size, track=0):
    sc = size / upm; d = []
    for ch in txt:
        g = cmap[ord(ch)]; pen = SVGPathPen(gs)
        tp = TransformPen(pen, (sc, 0, 0, -sc, x, y)); gs[g].draw(tp); d.append(pen.getCommands())
        x += hm[g][0] * sc + track
    return ' '.join(d), x
ICON = '''<path d="M0 0H39A50 50 0 0 1 39 100H0Z" fill="{g}" stroke="{st}" stroke-width="{sw}"/>
<path d="M0 30L33 12L66 30V89H0Z" fill="#ebe0bd"/>
<path d="M-1 31.5L33 12.5L67.5 31.5" fill="none" stroke="#b23b31" stroke-width="5.5" stroke-linejoin="round" stroke-linecap="round"/>
<path d="M25 33.5A8 8 0 0 1 41 33.5Z" fill="#7a4a22"/><path d="M27.5 33.5A5.5 5.5 0 0 1 38.5 33.5Z" fill="#e9d9b0" opacity=".35"/>
<path d="M12 49h42l-3 5H15Z" fill="#4c3118"/>
<g fill="#4f8a3a">{tufts}</g><g fill="#e6c65a">{flowers}</g>
<path d="M20 89V71a13 13 0 0 1 26 0v18Z" fill="#a0602c"/><path d="M20 89V71a13 13 0 0 1 26 0v18" fill="none" stroke="#6e3f19" stroke-width="1.6"/>
<circle cx="40" cy="80" r="1.4" fill="#3a220e"/>'''
tufts = ''.join(f'<ellipse cx="{14+i*4}" cy="{47.5-(i%2)}" rx="2.6" ry="{2.4+(i%3)*.5}"/>' for i in range(10))
flowers = ''.join(f'<circle cx="{16+i*7}" cy="{45.2}" r="1"/>' for i in range(6))
def logo(g, txt, stack=False, st='none', sw=0):
    icon = ICON.format(g=g, tufts=tufts, flowers=flowers, st=st, sw=sw)
    if stack:
        p1, w1 = text_path("D’VITÓRIA", 0, 0, 40)
        p2, w2 = text_path("Materiais de Construção", 0, 0, 17.4)
        W = max(w1, w2); H = 100 + 12 + 34 + 12 + 22
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 {W+4} {H+4}"><g transform="translate({W/2-36} 8) scale(.8)">{icon}</g><path transform="translate({(W-w1)/2} 146)" d="{p1}" fill="{txt}"/><rect x="{(W-w1)/2+4}" y="154" width="{w1-8}" height="3" fill="{txt}"/><path transform="translate({(W-w2)/2} 176)" d="{p2}" fill="{txt}"/></svg>'
    p1, w1 = text_path("D’VITÓRIA", 0, 0, 40)
    p2, w2 = text_path("Materiais de Construção", 0, 0, 17.6)
    x0 = 104; W = x0 + max(w1, w2)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 {W+4} 104">{icon}<path transform="translate({x0} 50)" d="{p1}" fill="{txt}"/><rect x="{x0+2}" y="60" width="{w1-4}" height="3" fill="{txt}"/><path transform="translate({x0+(w1-w2)/2} 86)" d="{p2}" fill="{txt}"/></svg>'
import sys
out = sys.argv[1]
open(f'{out}/logo.svg', 'w').write(logo('#18803f', '#1b5e37'))
open(f'{out}/logo-branca.svg', 'w').write(logo('#0d6b35', '#ffffff', st='#ffffff', sw=5))
open(f'{out}/logo-vertical.svg', 'w').write(logo('#18803f', '#1b5e37', True))
icon = ICON.format(g='#18803f', tufts=tufts, flowers=flowers, st='none', sw=0)
open(f'{out}/icone.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 93 104">{icon}</svg>')
