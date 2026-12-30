"""Builds every logo file from one set of shapes. Needs macOS for the PNGs."""
from pathlib import Path
B=Path(__file__).parent; INK='#10141B'; PAPER='#EEF2F7'; ODD='#FF5A2B'
F='M12 6h80a6 6 0 0 1 6 6v18a6 6 0 0 1-6 6H40a4 4 0 0 0-4 4v80a6 6 0 0 1-6 6H12a6 6 0 0 1-6-6V12a6 6 0 0 1 6-6z'
T='M186 6h96a6 6 0 0 1 6 6v18a6 6 0 0 1-6 6h-29a4 4 0 0 0-4 4v80a6 6 0 0 1-6 6h-18a6 6 0 0 1-6-6V40a4 4 0 0 0-4-4h-29a6 6 0 0 1-6-6V12a6 6 0 0 1 6-6z'
BAR=f'<rect x="52" y="54" width="50" height="28" rx="5" fill="{ODD}" transform="rotate(-14 77 68)"/>'
GLOW=lambda i,x,y,r,o=.6:f'<defs><radialGradient id="{i}" gradientUnits="userSpaceOnUse" cx="{x}" cy="{y}" r="{r}"><stop offset="0" stop-color="{ODD}" stop-opacity="{o}"/><stop offset="1" stop-color="{ODD}" stop-opacity="0"/></radialGradient></defs>'
f=lambda c:f'<path fill="{c}" d="{F}"/>{BAR}'
word=lambda c:f(c)+f'<rect x="128" y="6" width="30" height="120" rx="6" fill="{c}"/><path fill="{c}" d="{T}"/>'
svg=lambda w,h,b,v=None:f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{v or f"0 0 {w} {h}"}" role="img" aria-label="F.I.T.">{b}</svg>\n'
stars=lambda L:''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#dbe7ff" opacity="{o}"/>' for x,y,r,o in L)
import random; R=random.Random(4); S=stars([(R.randrange(1280),R.randrange(640),R.choice([1,1,1.4,2.2]),round(R.uniform(.25,.95),2)) for _ in range(110)])
O={'icon.svg':svg(512,512,GLOW('g',318,254,230)+f'<rect width="512" height="512" rx="116" fill="#0C1016"/><rect width="512" height="512" rx="116" fill="url(#g)"/><g transform="translate(116 72) scale(2.78)">{f(PAPER)}</g>'),
 'mark.svg':svg(108,132,f(INK)),'mark-dark.svg':svg(108,132,f(PAPER)),'logo.svg':svg(294,132,word(INK)),'logo-dark.svg':svg(294,132,word(PAPER)),
 'social.svg':svg(1280,640,GLOW('g',517,300,420,.5)+f'<rect width="1280" height="640" fill="#07090D"/>{S}<rect width="1280" height="640" fill="url(#g)"/><g transform="translate(346 188) scale(2)">{word(PAPER)}</g>')}
for n,s in O.items(): (B/n).write_text(s)
def png(n,o,w,h):
    from AppKit import NSImage,NSBitmapImageRep,NSGraphicsContext,NSMakeRect,NSDeviceRGBColorSpace
    i=NSImage.alloc().initWithContentsOfFile_(str(B/n)); r=NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(None,w,h,8,4,True,False,NSDeviceRGBColorSpace,0,0); NSGraphicsContext.saveGraphicsState(); NSGraphicsContext.setCurrentContext_(NSGraphicsContext.graphicsContextWithBitmapImageRep_(r)); i.drawInRect_(NSMakeRect(0,0,w,h)); NSGraphicsContext.restoreGraphicsState(); r.representationUsingType_properties_(4,{}).writeToFile_atomically_(str(B/o),True)
if __name__=='__main__': png('icon.svg','icon.png',512,512); png('social.svg','social.png',1280,640)
