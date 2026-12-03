# Para cada TEX0 escrito na lista de desenho de um quadro: existe um upload (IMAGE) no mesmo quadro, antes dele, com
# DBP = TBP0 e o mesmo formato? E a paleta (CBP)? Mede se as texturas podem vir direto dos uploads (fase 3 do Celosia).
import sys, struct, collections
ram=open(sys.argv[1],'rb').read()
u32=lambda a: struct.unpack_from('<I', ram, a & 0x1FFFFFF)[0]
u64=lambda a: struct.unpack_from('<Q', ram, a & 0x1FFFFFF)[0]
W=[]; PH=[]; SRC=[]
def seg(codes, addr, qwc):
    W.extend(codes); PH.extend((2,3)); SRC.extend((None,None))
    for k in range(qwc*4): W.append(u32(addr+4*k)); PH.append(k%4); SRC.append(addr+4*k)
a=u32(0x754C80+(int(sys.argv[2]) if len(sys.argv)>2 else 0)*0x80); stack=[]; n=0
while n<3_000_000:
    n+=1; tag=u64(a); qwc=tag&0xFFFF; tid=(tag>>28)&7; addr=(tag>>32)&0x7FFFFFFF; codes=(u32(a+8),u32(a+12))
    if tid==1: seg(codes,a+16,qwc); a=a+16+qwc*16
    elif tid==2: seg(codes,a+16,qwc); a=addr
    elif tid in (3,4): seg(codes,addr,qwc); a+=16
    elif tid==5: seg(codes,a+16,qwc); stack.append(a+16+qwc*16); a=addr
    elif tid==6:
        seg(codes,a+16,qwc)
        if not stack: break
        a=stack.pop()
    else: seg(codes,addr if tid==0 else a+16,qwc); break
# fluxo GIF contínuo (DIRECT/DIRECTHL), com a origem de cada palavra
G=[]; GS=[]; i=0; N=len(W)
while i<N:
    c=W[i]; cmd=(c>>24)&0x7F; imm=c&0xFFFF; num=(c>>16)&0xFF; i+=1
    if cmd==0x4A: i+=(num or 256)*2
    elif cmd in (0x50,0x51):
        q=imm or 65536
        while i<N and PH[i]!=0: i+=1
        G.extend(W[i:i+q*4]); GS.extend(SRC[i:i+q*4]); i+=q*4
    elif cmd>=0x60:
        vn=(cmd>>2)&3; vl=cmd&3; nn=num or 256
        sz=((32>>vl)*(vn+1)*nn+31)//32
        i+=sz
    elif cmd in (0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x10,0x11,0x13,0x14,0x15,0x17,0x00): pass
    elif cmd in (0x20,): i+=1
    elif cmd in (0x30,0x31): i+=4
uploads={}  # dbp -> (psm, w, h, src)
bit=trx=None; stats=collections.Counter(); faltam=collections.Counter()
j=0; NG=len(G)
while j+4<=NG:
    lo=G[j]|(G[j+1]<<32); hi=G[j+2]|(G[j+3]<<32); j+=4
    nloop=lo&0x7FFF; flg=(lo>>58)&3; nreg=((lo>>60)&0xF) or 16
    if flg==0:
        regs=[(hi>>(4*k))&0xF for k in range(nreg)]
        for _ in range(nloop):
            for r in regs:
                if r==0xE:
                    d=G[j]|(G[j+1]<<32); ad=G[j+2]&0xFF
                    if ad==0x50: bit=d
                    elif ad==0x52: trx=d
                    elif ad in (0x06,0x07):
                        tbp=d&0x3FFF; psm=(d>>20)&0x3F; cbp=(d>>37)&0x3FFF; cpsm=(d>>51)&0xF
                        stats['tex0']+=1
                        u=uploads.get(tbp)
                        if u and u[0]==psm: stats['tex com upload no quadro']+=1
                        else: faltam[(hex(tbp),psm)]+=1
                        if psm in (0x13,0x14,0x1B,0x24,0x2C):
                            stats['tex com paleta']+=1
                            if cbp in uploads: stats['paleta com upload no quadro']+=1
                j+=4
    elif flg==2:
        if bit is not None and trx is not None:
            dbp=(bit>>32)&0x3FFF; dpsm=(bit>>56)&0x3F; w=trx&0xFFF; h=(trx>>32)&0xFFF
            uploads[dbp]=(dpsm,w,h,GS[j] if j<len(GS) else None); stats['uploads']+=1
        j+=nloop*4
    else:
        j+=nloop*((nreg*2+3)//4)*4 if flg==1 else 0
print(dict(stats))
print('TEX0 sem upload no quadro (tbp, psm): ', len(faltam), 'distintos;', faltam.most_common(8))
