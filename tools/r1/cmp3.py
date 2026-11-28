# Comparação determinística: gsfield-<tick>.ppm do teste x referência, field a field.
import sys,glob,os,re,numpy as np
from PIL import Image
R,T=sys.argv[1],sys.argv[2]
rows=[]
for p in sorted(glob.glob(R+'/gsfield-*.ppm'), key=lambda x:int(re.search(r'(\d+)\.ppm',x).group(1))):
    q=T+'/'+os.path.basename(p)
    if not os.path.exists(q): continue
    a=np.asarray(Image.open(p),dtype=np.int16); b=np.asarray(Image.open(q),dtype=np.int16)
    if a.shape!=b.shape: rows.append((os.path.basename(p),-1,-1,0)); continue
    d=np.abs(a-b).max(axis=2); rows.append((os.path.basename(p),(d==0).mean(),(d<=8).mean(),(a.max(axis=2)>8).mean()))
e=np.array([r[1] for r in rows]); l=np.array([r[2] for r in rows])
print(f"{os.path.basename(T)} x {os.path.basename(R)}: {len(rows)} fields | pixels idênticos: mediana {np.median(e):.4f}, mínimo {e.min():.4f} | diferença <=8: mediana {np.median(l):.4f}, mínimo {l.min():.4f} | fields 100% idênticos: {np.mean(e==1.0)*100:.0f}%")
if len(sys.argv)>3:
    for r in rows: print('  %s iguais %.4f <=8 %.4f conteúdo %.3f'%r)
