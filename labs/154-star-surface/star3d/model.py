import torch
from torch import nn

def fourier(x):
    freq=(2.**torch.arange(6,device=x.device,dtype=x.dtype))*torch.pi
    a=x[...,None]*freq
    return torch.cat([x,a.sin().flatten(-2),a.cos().flatten(-2)],dim=-1)

class Encoder(nn.Module):
    def __init__(self):
        super().__init__();layers=[];prev=4
        for width in [16,32,64,96]:layers.extend([nn.Conv2d(prev,width,3,2,1),nn.SiLU()]);prev=width
        self.conv=nn.Sequential(*layers);self.view=nn.Sequential(nn.Linear(112,128),nn.SiLU());self.pool=nn.Linear(128,128)
    def forward(self,images,poses,single=False):
        if single:images,poses=images[:,:1],poses[:,:1]
        b,v,c,h,w=images.shape
        features=self.conv(images.reshape(b*v,c,h,w)).mean((-1,-2)).reshape(b,v,96)
        return self.pool(self.view(torch.cat([features,poses],-1)).mean(1))

def mlp(inputs,outputs):
    layers=[]
    for i in range(4):layers.extend([nn.Linear(inputs if i==0 else 128,128),nn.SiLU()])
    return nn.Sequential(*layers,nn.Linear(128,outputs))

class SurfaceModel(nn.Module):
    def __init__(self,single=False):
        super().__init__();self.encoder=Encoder();self.decoder=mlp(167,7);self.single=single
    def encode(self,images,poses):return self.encoder(images,poses,self.single)
    def query(self,condition,xyz):
        z=self.decoder(torch.cat([condition[:,None,:].expand(-1,xyz.shape[1],-1),fourier(xyz)],-1))
        return {'sdf':z[...,0].tanh(),'material':torch.cat([z[...,1:5].sigmoid(),.08+.84*z[...,5:6].sigmoid()],-1),'star':z[...,6]}
    def forward(self,images,poses,xyz):return self.query(self.encode(images,poses),xyz)

class ViewModel(nn.Module):
    def __init__(self):
        super().__init__();self.encoder=Encoder();self.decoder=mlp(166,8)
    def encode(self,images,poses):return self.encoder(images,poses)
    def query(self,condition,pixels,cameras):
        z=self.decoder(torch.cat([condition[:,None,:].expand(-1,pixels.shape[1],-1),fourier(pixels),cameras],-1))
        return {'mask':z[...,0],'depth':2+2*z[...,1].sigmoid(),
                'material':torch.cat([z[...,2:6].sigmoid(),.08+.84*z[...,6:7].sigmoid()],-1),'star':z[...,7]}
    def forward(self,images,poses,pixels,cameras):return self.query(self.encode(images,poses),pixels,cameras)

def create(variant):
    if variant=='independent_views':return ViewModel()
    if variant not in ['shared','no_consistency','single_view']:raise ValueError(variant)
    return SurfaceModel(single=variant=='single_view')
