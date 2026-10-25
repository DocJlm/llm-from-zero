import numpy as np
import torch
from torch import nn
from .cameras import LOW,HIGH

class Encoder(nn.Module):
    def __init__(self):
        super().__init__();layers=[];channels=[3,16,32,64,96]
        for a,b in zip(channels,channels[1:]):layers += [nn.Conv2d(a,b,3,stride=2,padding=1),nn.SiLU()]
        self.conv=nn.Sequential(*layers)
        self.image=nn.Sequential(nn.Flatten(),nn.Linear(2304,128),nn.SiLU())
        self.camera=nn.Sequential(nn.Linear(144,128),nn.SiLU())
    def forward(self,conditions):
        device=next(self.parameters()).device
        counts=[len(c['images']) for c in conditions]
        if not counts or any(n not in [1,2] for n in counts):raise ValueError('Actual one/two view inputs only')
        images=torch.from_numpy(np.concatenate([c['images'] for c in conditions])).to(device)
        cameras=torch.from_numpy(np.concatenate([c['cameras'] for c in conditions])).to(device)
        z=self.image(self.conv(images));z=self.camera(torch.cat([z,cameras],dim=-1))
        return torch.stack([a.mean(0) for a in z.split(counts)])
class ParameterModel(nn.Module):
    def __init__(self):
        super().__init__();self.encoder=Encoder();self.head=nn.Sequential(nn.Linear(128,128),nn.SiLU(),nn.Linear(128,7))
        self.register_buffer('low',torch.tensor(LOW));self.register_buffer('span',torch.tensor(HIGH-LOW))
    def forward(self,conditions):
        raw=self.head(self.encoder(conditions));u=raw[:,:6].sigmoid()
        return {'unit_parameters':u,'parameters':self.low+u*self.span,'branch_logit':raw[:,6]}
class PixelModel(nn.Module):
    def __init__(self):
        super().__init__();self.encoder=Encoder();self.head=nn.Sequential(nn.Linear(162,128),nn.SiLU(),nn.Linear(128,128),nn.SiLU(),nn.Linear(128,5))
    def forward(self,conditions,target_camera,pixels):
        return self.decode(self.encoder(conditions),target_camera,pixels)
    def decode(self,z,target_camera,pixels):
        n=pixels.shape[1]
        raw=self.head(torch.cat([z[:,None,:].expand(-1,n,-1),target_camera[:,None,:].expand(-1,n,-1),pixels],-1))
        return {'rgb':raw[...,:3].sigmoid(),'depth':.05+10*raw[...,3].sigmoid(),'hit_logit':raw[...,4]}
def create(kind):
    if kind not in {'M','S','V'}:raise ValueError('Unknown model')
    return PixelModel() if kind=='V' else ParameterModel()
