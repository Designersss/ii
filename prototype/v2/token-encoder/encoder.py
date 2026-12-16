"""Small trainable local-context and cross-token interaction encoder (NumPy).
All gradients explicit, no pretrained neural weights. Research-only.
"""
import hashlib,math,json,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"entailment"))
import train as sparse
V=8192
D=24
L=28
B=96
SEED=2026121631
def ids(text):
    ws=sparse.words(text)
    # Pad id zero; stable hashing, unknown words share hash buckets.
    return [1+int.from_bytes(hashlib.blake2s(w.encode(),digest_size=4).digest(),"little")%(V-1) for w in ws[:L]] or [1]
def encode(rows,boolean=False):
    a=np.zeros((len(rows),L),np.int32);b=a.copy();y=np.empty(len(rows),np.int32)
    for i,(_,p,q,label) in enumerate(rows):
        if boolean:p=sparse.sentence_candidates(p,q)[0][2]
        x,z=ids(p),ids(q);a[i,:len(x)]=x;b[i,:len(z)]=z;y[i]=int(label)
    return a,b,y
def softmax(z):
    z=z-z.max(axis=-1,keepdims=True);e=np.exp(z);return e/e.sum(axis=-1,keepdims=True)
def shift(x):
    left=np.zeros_like(x);right=left.copy();left[:,1:]=x[:,:-1];right[:,:-1]=x[:,1:]
    return np.concatenate([left,x,right],axis=-1)
def unshift(g):
    a,b,c=np.split(g,3,axis=-1);out=b.copy();out[:,:-1]+=a[:,1:];out[:,1:]+=c[:,:-1];return out
class Model:
    def __init__(self,classes,seed=SEED,base=None):
        rng=np.random.default_rng(seed)
        rand=lambda shape,scale:(rng.standard_normal(shape)*scale).astype(np.float32)
        self.p={"E":rand((V,D),.12),"C":rand((3*D,D),1/math.sqrt(3*D)),"cb":np.zeros(D,np.float32),
                "G":rand((4*D,D),1/math.sqrt(4*D)),"gb":np.zeros(D,np.float32),
                "H":rand((2*D,classes),1/math.sqrt(2*D)),"hb":np.zeros(classes,np.float32)}
        if base:
            for k in ("E","C","cb","G","gb"):self.p[k]=base[k].copy()
        self.p["E"][0]=0
        self.m={k:np.zeros_like(v) for k,v in self.p.items()};self.v={k:np.zeros_like(v) for k,v in self.p.items()};self.step=0
    def forward(self,a,b,cache=False):
        p=self.p;ma=(a!=0)[...,None];mb=(b!=0)[...,None]
        xa=shift(p["E"][a]);xb=shift(p["E"][b])
        ha=np.tanh(xa@p["C"]+p["cb"])*ma;hb=np.tanh(xb@p["C"]+p["cb"])*mb
        sim=ha@hb.transpose(0,2,1)/math.sqrt(D)
        sim+=1.5*((a[:,:,None]==b[:,None,:])&(a[:,:,None]!=0))
        aa=softmax(np.where(mb.transpose(0,2,1),sim,-1e9))
        ab=softmax(np.where(ma.transpose(0,2,1),sim.transpose(0,2,1),-1e9))
        qa=aa@hb;qb=ab@ha
        fa=np.concatenate([ha,qa,ha-qa,ha*qa],axis=-1);fb=np.concatenate([hb,qb,hb-qb,hb*qb],axis=-1)
        ga=np.tanh(fa@p["G"]+p["gb"])*ma;gb=np.tanh(fb@p["G"]+p["gb"])*mb
        na=ma.sum(1).astype(np.float32);nb=mb.sum(1).astype(np.float32)
        u=np.concatenate([ga.sum(1)/na,gb.sum(1)/nb],axis=-1)
        logits=u@p["H"]+p["hb"]
        return (logits,(a,b,ma,mb,xa,xb,ha,hb,aa,ab,qa,qb,fa,fb,ga,gb,na,nb,u)) if cache else logits
    def gradients(self,a,b,y):
        logits,t=self.forward(a,b,True);p=self.p
        a,b,ma,mb,xa,xb,ha,hb,aa,ab,qa,qb,fa,fb,ga,gb,na,nb,u=t
        prob=softmax(logits);loss=-np.log(np.maximum(prob[np.arange(len(y)),y],1e-12)).mean()
        dz=prob.copy();dz[np.arange(len(y)),y]-=1;dz/=len(y)
        g={"H":u.T@dz,"hb":dz.sum(0)};du=dz@p["H"].T;da,db=np.split(du,2,axis=-1)
        dga=da[:,None,:]/na[:,None,:]*ma*(1-ga*ga);dgb=db[:,None,:]/nb[:,None,:]*mb*(1-gb*gb)
        flat=lambda x:x.reshape(-1,x.shape[-1])
        g["G"]=flat(fa).T@flat(dga)+flat(fb).T@flat(dgb);g["gb"]=dga.sum((0,1))+dgb.sum((0,1))
        def compare(df,h,q):
            x,y,z,w=np.split(df,4,axis=-1);return x+z+w*q,y-z+w*h
        dha,dqa=compare(dga@p["G"].T,ha,qa);dhb,dqb=compare(dgb@p["G"].T,hb,qb)
        tr=lambda x:x.transpose(0,2,1)
        dhb+=tr(aa)@dqa;dha+=tr(ab)@dqb
        daa=dqa@tr(hb);dab=dqb@tr(ha)
        dsa=aa*(daa-(aa*daa).sum(-1,keepdims=True));dsb=ab*(dab-(ab*dab).sum(-1,keepdims=True))
        ds=(dsa+tr(dsb))/math.sqrt(D)
        dha+=ds@hb;dhb+=tr(ds)@ha
        dca=dha*ma*(1-ha*ha);dcb=dhb*mb*(1-hb*hb)
        g["C"]=flat(xa).T@flat(dca)+flat(xb).T@flat(dcb);g["cb"]=dca.sum((0,1))+dcb.sum((0,1))
        g["E"]=np.zeros_like(p["E"]);np.add.at(g["E"],a,unshift(dca@p["C"].T));np.add.at(g["E"],b,unshift(dcb@p["C"].T));g["E"][0]=0
        return float(loss),g
    def update(self,a,b,y,lr):
        loss,g=self.gradients(a,b,y);self.step+=1
        for k,x in self.p.items():
            z=g[k];self.m[k]=.9*self.m[k]+.1*z;self.v[k]=.999*self.v[k]+.001*z*z
            x-=lr*(self.m[k]/(1-.9**self.step))/(np.sqrt(self.v[k]/(1-.999**self.step))+1e-8)
        return loss
    def save(self,p):np.savez(p,**self.p)
    @classmethod
    def load(cls,p):
        with np.load(p,allow_pickle=False) as z:
            m=cls(z["hb"].size);assert set(z.files)==set(m.p)
            for k in m.p:
                assert z[k].shape==m.p[k].shape and np.isfinite(z[k]).all()
                m.p[k]=z[k].copy()
        return m
def metrics(model,data):
    a,b,y=data;z=np.concatenate([model.forward(a[i:i+B],b[i:i+B]) for i in range(0,len(y),B)])
    pr=z.argmax(1);m=np.sort(z,axis=1);return pr,m[:,-1]-m[:,-2],int((pr==y).sum())
def check_grad():
    m=Model(3);a=np.array([[2,3,4,0],[4,2,0,0]],np.int32);b=np.array([[3,5,0,0],[6,2,3,0]],np.int32);y=np.array([0,2])
    loss,g=m.gradients(a,b,y)
    def f():return float(-np.log(softmax(m.forward(a,b))[np.arange(2),y]).mean())
    results=[]
    for k,i in (("E",(2,0)),("C",(2,3)),("cb",(1,)),("G",(3,4)),("gb",(0,)),("H",(3,1)),("hb",(0,))):
        x=m.p[k][i].copy();eps=.002;m.p[k][i]=x+eps;v=f();m.p[k][i]=x-eps;w=f();m.p[k][i]=x
        num=(v-w)/(2*eps);ana=float(g[k][i]);assert abs(num-ana)<.00025,(k,num,ana)
        results.append([k,num,ana])
    assert np.isfinite(loss)
    assert np.allclose(m.forward(a,b),m.forward(np.pad(a,((0,0),(0,3))),np.pad(b,((0,0),(0,3)))),atol=1e-6)
    return results
def train(model,fit,cal,epochs,lr,out):
    rng=np.random.default_rng(SEED+1);a,b,y=fit;hist=[]
    for ep in range(epochs):
        ix=rng.permutation(len(y));loss=[]
        for i in range(0,len(ix),B):
            j=ix[i:i+B];loss.append(model.update(a[j],b[j],y[j],lr))
        _,_,n=metrics(model,cal);r={"epoch":ep+1,"loss":float(np.mean(loss)),"cal_correct":n,"cal_n":len(cal[2])};hist.append(r);print(json.dumps(r),flush=True)
        if ep==0:model.save(out.with_name(out.stem+"-early.npz"))
    model.save(out);return hist
def load_rows(p,n):return json.loads((p/(n+".json")).read_text())
def main():
    old,work=map(Path,sys.argv[1:3]);mode=sys.argv[3]
    if mode=="controls":
        print(json.dumps(check_grad()));return
    if mode=="nli":
        fit=encode(load_rows(old,"snli-fit"));cal=encode(load_rows(old,"snli-val"));m=Model(3);hist=train(m,fit,cal,4,.003,work/"nli.npz")
    else:
        fit=encode(load_rows(old,"bool-fit"),True);cal=encode(load_rows(old,"bool-cal"),True)
        m=Model(2,seed=SEED+2,base=Model.load(work/"nli.npz").p if mode=="transfer" else None)
        hist=train(m,fit,cal,6,.002,work/(mode+".npz"))
    (work/(mode+"-history.json")).write_text(json.dumps(hist,indent=2)+"\n")
if __name__=="__main__":main()
