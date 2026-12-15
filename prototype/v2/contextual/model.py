"""Small contextual encoder / goal-tree decoder, trained from scratch."""
import torch
from torch import nn
from data import C,L,T,BOS,PAD
D=64
class Model(nn.Module):
 def __init__(self,vocab_size):
  super().__init__()
  self.words=nn.Embedding(vocab_size,D,padding_idx=0)
  self.pos=nn.Embedding(L,D)
  self.numbers=nn.Linear(4,D,bias=False)
  self.encoder=nn.TransformerEncoder(nn.TransformerEncoderLayer(D,4,128,.1,batch_first=True,activation="gelu",norm_first=True),2,enable_nested_tensor=False)
  self.encnorm=nn.LayerNorm(D)
  self.out=nn.Embedding(C+2,D,padding_idx=PAD)
  self.outpos=nn.Embedding(T,D)
  self.decoder=nn.TransformerDecoder(nn.TransformerDecoderLayer(D,4,128,.1,batch_first=True,activation="gelu",norm_first=True),1)
  self.norm=nn.LayerNorm(D)
  self.fixed=nn.Linear(D,C)
  self.pointer=nn.Linear(D,D,bias=False)
 def encode(self,x,f):
  mask=x.eq(0)
  enc=self.words(x)+self.pos(torch.arange(x.shape[1],device=x.device))[None,:,:]+self.numbers(f)
  return self.encnorm(self.encoder(enc,src_key_padding_mask=mask)),mask
 def decode(self,enc,mask,slots,y):
  steps=y.shape[1]
  tgt=self.out(y)+self.outpos(torch.arange(steps,device=y.device))[None,:,:]
  causal=torch.ones(steps,steps,dtype=torch.bool,device=y.device).triu(1)
  z=self.norm(self.decoder(tgt,enc,tgt_mask=causal,memory_key_padding_mask=mask))
  score=self.fixed(z)
  selected=enc.gather(1,slots.clamp_min(0)[:,:,None].expand(-1,-1,D))
  pointers=(self.pointer(z)@selected.transpose(1,2))/(D**.5)
  return torch.cat((pointers.masked_fill(slots[:,None,:].lt(0),-1e4),score[:,:,8:]),dim=-1)
 def forward(self,x,f,slots,y):
  enc,mask=self.encode(x,f);return self.decode(enc,mask,slots,y)
