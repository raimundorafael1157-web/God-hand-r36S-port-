import sys,statistics as st
def mon(p):
    rows=[]
    for l in open(p):
        if l.startswith('#'): continue
        f=[x.strip() for x in l.split('|')]
        if len(f)<6: continue
        t=float(f[0]); th={}
        for e in f[1].split(';'):
            e=e.split()
            if len(e)>=4: th[e[0]+' '+e[1]]=int(e[2])+int(e[3])
        temps=[int(x) for x in f[3].split(',') if x]
        rows.append((t,th,int(f[2]),temps,f[4],f[5]))
    return rows
for p in sys.argv[1:]:
    r=mon(p); print('==',p,len(r),'amostras, t',r[0][0],'..',r[-1][0])
    # cpu% per thread over windows
    def pct(a,b):
        dt=b[0]-a[0]; out={}
        for k,v in b[1].items():
            if k in a[1]: out[k]=(v-a[1][k])/dt  # ticks/s = %
        return out
    segs=[(0,len(r)-1)]
    n=len(r); 
    for i in range(0,n-1,max(1,n//6)): segs.append((i,min(i+n//6,n-1)))
    for a,b in segs:
        c=pct(r[a],r[b]); top=sorted(c.items(),key=lambda x:-x[1])[:5]
        print(f' t {r[a][0]:.0f}-{r[b][0]:.0f}s:',', '.join(f'{k.split()[1]}{k.split()[0]} {v:.0f}%' for k,v in top))
    rss=[x[2] for x in r]; tm=[max(x[3]) for x in r]
    print(' RSS MB min/max/final',min(rss)//1024,max(rss)//1024,rss[-1]//1024,' temp C min/max/final',min(tm)/1000,max(tm)/1000,tm[-1]/1000)
    print(' cpu kHz',sorted(set(x[4] for x in r)),' gpu',sorted(set(x[5] for x in r)))
