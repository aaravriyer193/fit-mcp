"""Builds every logo file from one set of shapes. Needs macOS for the PNGs."""
from pathlib import Path
B=Path(__file__).parent; INK='#15171C'; PAPER='#F6F5F1'; ODD='#FF4A1C'
def f(x,y,u,c,odd=ODD): # u = one unit; the F is 9 wide and 12 tall
    p=lambda v:f'{v:.2f}'.rstrip('0').rstrip('.')
    ax,ay,aw,ah=x+4.05*u,y+5.15*u,4.7*u,2.8*u
    return f'<path fill="{c}" d="M{p(x)} {p(y)}h{p(9*u)}v{p(3*u)}h{p(-6*u)}v{p(9*u)}h{p(-3*u)}z"/><rect fill="{odd}" x="{p(ax)}" y="{p(ay)}" width="{p(aw)}" height="{p(ah)}" transform="rotate(-11 {p(ax+aw/2)} {p(ay+ah/2)})"/>'
def word(x,y,u,c):
    r=lambda a,b,w,h:f'<rect fill="{c}" x="{x+a*u:g}" y="{y+b*u:g}" width="{w*u:g}" height="{h*u:g}"/>'
    return f(x,y,u,c)+r(11.5,0,3,12)+f'<path fill="{c}" d="M{x+17*u:g} {y:g}h{10*u:g}v{3*u:g}h{-3.5*u:g}v{9*u:g}h{-3*u:g}v{-9*u:g}h{-3.5*u:g}z"/>'
def svg(w,h,b,bg=None,rx=0): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="F.I.T.">'+(f'<rect width="{w}" height="{h}" rx="{rx}" fill="{bg}"/>' if bg else '')+b+'</svg>\n'
O={'icon.svg':svg(512,512,f(130,94,27,PAPER),INK,112),'mark.svg':svg(108,132,f(6,6,10,INK)),'mark-dark.svg':svg(108,132,f(6,6,10,PAPER)),'logo.svg':svg(282,132,word(6,6,10,INK)),'logo-dark.svg':svg(282,132,word(6,6,10,PAPER)),
 'social.svg':svg(1280,640,word(370,200,20,PAPER),INK)}
for n,s in O.items(): (B/n).write_text(s)
def png(n,o,w,h):
    from AppKit import NSImage,NSBitmapImageRep,NSGraphicsContext,NSMakeRect,NSDeviceRGBColorSpace
    i=NSImage.alloc().initWithContentsOfFile_(str(B/n)); r=NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(None,w,h,8,4,True,False,NSDeviceRGBColorSpace,0,0); NSGraphicsContext.saveGraphicsState(); NSGraphicsContext.setCurrentContext_(NSGraphicsContext.graphicsContextWithBitmapImageRep_(r)); i.drawInRect_(NSMakeRect(0,0,w,h)); NSGraphicsContext.restoreGraphicsState(); r.representationUsingType_properties_(4,{}).writeToFile_atomically_(str(B/o),True)
if __name__=='__main__': png('icon.svg','icon.png',512,512); png('social.svg','social.png',1280,640)
