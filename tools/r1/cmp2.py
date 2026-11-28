# Para cada quadro do teste: melhor correspondência entre os quadros de referência (vários runs de CPU), fields +-8.
import sys,glob,os,re,numpy as np
from PIL import Image
def load(d):
    out=[]
    for p in glob.glob(d+'/field-*.png'):
        n=int(re.search(r'field-(\d+)',p).group(1)); out.append((n,p))
    return out
refs=[]
for d in sys.argv[1].split(','):
    refs+=load(d)
cache={}
def img(p):
    if p not in cache: cache[p]=np.asarray(Image.open(p).convert('RGB'),dtype=np.int16)
    return cache[p]
for d in sys.argv[2:]:
    res=[]
    for n,p in sorted(load(d)):
        if n<4935 or n>5110: continue
        b=img(p); best=0;bl=0
        for m,q in refs:
            if abs(m-n)<=8 and q!=p:
                dd=np.abs(img(q)-b).max(axis=2); e=(dd==0).mean()
                if e>best: best=e; bl=(dd<=8).mean()
        res.append((n,best,bl))
    if not res: print(os.path.basename(d),'nada'); continue
    e=np.array([r[1] for r in res]); l=np.array([r[2] for r in res])
    print(f"{os.path.basename(d):22s} quadros {len(res):3d} | melhor correspondência: >=99% iguais {np.mean(e>=0.99)*100:5.1f}% dos quadros, >=95% {np.mean(e>=0.95)*100:5.1f}%, mediana {np.median(e):.4f}, pior {e.min():.4f} (<=8: {l[e.argmin()]:.3f})")
