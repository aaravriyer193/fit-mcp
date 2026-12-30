"""Famous past fakes from Wikimedia Commons. Nothing was tuned on these."""
import json; from PIL import Image; from fit_mcp.look import rgb,ai_image,AI,compare
P='data/famous/'; lab=lambda s:'strong' if s>=AI['strong'] else 'weak' if s>=AI['weak'] else 'none'; O=dict(ai={},real={},edits={})
for k,n in {'002':'Hollywood sign wildfire hoax, 2025','009':'GAN face','011':'Two GAN faces','012':'Pope in a puffer jacket, 2023','017':'Trump arrest 1, 2023','018':'Trump arrest 2, 2023','019':'Trump arrest 3, 2023'}.items(): s=ai_image(rgb(P+k+'.jpg')); O['ai'][n]=lab(s); print('AI  ',n,round(s,1),lab(s))
for k,n in {'001':'Lenin and Stalin, 1922','003':'Lenin speech, 1920','006':'Stage photo','007':'TED stage photo','010':'Lenin and Stalin, crop','013':'Queen and Mackenzie King'}.items(): s=ai_image(rgb(P+k+'.jpg')); O['real'][n]=lab(s); print('REAL',n,round(s,1),lab(s))
c=rgb(P+'000.jpg'); w,h=c.size; s=rgb(P+'016.jpg'); W,H=s.size
for n,a,b in(('Lincoln head on Calhoun body',c.crop((int(w*.03),int(h*.05),int(w*.495),int(h*.95))),c.crop((int(w*.535),int(h*.05),int(w*.98),int(h*.95)))),('Stalin retouched, 1922',rgb(P+'001.jpg'),rgb(P+'008.jpg')),('Stalin group, man removed 1',s.crop((0,0,int(W*.46),int(H*.44))),s.crop((int(W*.47),0,W,int(H*.44)))),('Stalin group, man removed 2',s.crop((int(W*.47),0,W,int(H*.44))),s.crop((0,int(H*.46),int(W*.46),H)))):
    r=compare(a,b); O['edits'][n]=r; print('EDIT',n,r)
json.dump(O,open('results/famous.json','w'),indent=1,ensure_ascii=False)
