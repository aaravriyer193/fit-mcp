import sys,torch,numpy as np; sys.path.insert(0,'../toolmark/src')
from transformers import Wav2Vec2Model
m=Wav2Vec2Model.from_pretrained('../toolmark/models/xlsr',attn_implementation='eager').eval().float(); m.encoder.layers=m.encoder.layers[:9]
class N(torch.nn.Module):
    def __init__(s): super().__init__(); s.m=m
    def forward(s,wave):
        h=s.m.feature_projection(s.m.feature_extractor(wave).transpose(1,2)); h=h[0] if isinstance(h,tuple) else h; h=h+s.m.encoder.pos_conv_embed(h); o=[]
        for i,l in enumerate(s.m.encoder.layers,1):
            h=l(h); h=h[0] if isinstance(h,tuple) else h
            if i in(5,7,9): d=h-h.mean(1,keepdim=True); o.append(torch.cat([h.mean(1),((d*d).sum(1)/(h.shape[1]-1)).sqrt()],-1))
        return torch.stack(o,1)
n=N(); w=torch.randn(1,80000); torch.onnx.export(n,(w,),'models/vf.onnx',input_names=['wave'],output_names=['f'],opset_version=17,dynamo=False); np.save('data/vf_check.npy',np.stack([w.numpy()[0],np.pad(n(w).detach().numpy().ravel(),(0,80000-3*2048))]))
