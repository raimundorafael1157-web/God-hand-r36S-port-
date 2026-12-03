import sys, struct, collections, hashlib, json
H=[]
ram = open(sys.argv[1],'rb').read()
OBJ = 0x754C80
def u32(a): return struct.unpack_from('<I', ram, a & 0x1FFFFFF)[0]
def u64(a): return struct.unpack_from('<Q', ram, a & 0x1FFFFFF)[0]
W=[]; PH=[]   # words of the VIF stream and their phase (word index within qword)
def seg(codes, addr, qwc):
    W.extend(codes); PH.extend((2,3))
    for k in range(qwc*4): W.append(u32(addr+4*k)); PH.append(k%4)
def walk(head):
    a=head; stack=[]; n=0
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
        elif tid==0: seg(codes,addr,qwc); break
        else: seg(codes,a+16,qwc); break
    return n
head=u32(OBJ+int(sys.argv[2])*0x80) if len(sys.argv)>2 else u32(OBJ)
tags=walk(head)
G=[]; st=collections.Counter(); by=collections.Counter(); ms=collections.Counter(); img=[]; prims=collections.Counter()
i=0; N=len(W)
while i<N:
    c=W[i]; cmd=(c>>24)&0x7F; imm=c&0xFFFF; num=(c>>16)&0xFF; i+=1
    if cmd in (0x14,0x15,0x17): st['vu1 run']+=1; ms[hex(imm*8) if cmd!=0x17 else 'cnt']+=1
    elif cmd==0x4A: st['MPG']+=1; by['MPG']+=(num or 256)*8; i+=(num or 256)*2
    elif cmd in (0x50,0x51):
        q=imm or 65536
        while i<N and PH[i]!=0: i+=1
        end=i+q*4; G.extend(W[i:end]); j=end
        while False:
            lo=W[j]|(W[j+1]<<32); hi=W[j+2]|(W[j+3]<<32) if j+3<N else 0
            nloop=lo&0x7FFF; flg=(lo>>58)&3; nreg=((lo>>60)&0xF) or 16
            j+=4
            if flg==0:
                if (lo>>46)&1: prims[(lo>>47)&7]+=1
                # A+D packets: look for TRXDIR / BITBLTBUF regs
                j+=nloop*nreg*4
            elif flg==1: j+=((nloop*nreg+1)//2)*4
            else: img.append(nloop*16); j+=nloop*4
        st['DIRECT']+=1; by['DIRECT']+=q*16; i=end
    elif cmd>=0x60:
        vn=(cmd>>2)&3; vl=cmd&3; n_=num or 256
        total = n_*2 if vl==3 else n_*(vn+1)*{0:4,1:2,2:1}[vl]
        st['UNPACK']+=1; by['UNPACK']+=total; i+=(total+3)//4
    elif cmd==0x20: i+=1
    elif cmd in (0x30,0x31): i+=4
    elif cmd in (0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x10,0x11,0x13): st[f'vif{cmd:02x}']+=1
    else: st['?']+=1
print(f"head=0x{head:08x} dmatags={tags} vifwords={N}")
print(dict(st)); print({k:f"{v/1024:.0f}KB" for k,v in by.items()})
print('vu1 entries', dict(ms)); print('images', len(img), f"{sum(img)/1024:.0f}KB", 'max', max(img) if img else 0)

# continuous GIF stream from all DIRECT payloads
j=0; n=len(G); cnt=collections.Counter(); qw=collections.Counter(); regs=collections.Counter()
while j+3<n:
    lo=G[j]|(G[j+1]<<32); hi=G[j+2]|(G[j+3]<<32); nloop=lo&0x7FFF; flg=(lo>>58)&3; nreg=((lo>>60)&0xF) or 16; j+=4
    cnt[flg]+=1
    if flg==0:
        if nreg==1 and (hi&0xF)==0xE:  # A+D
            for k in range(nloop): regs[G[j+4*k+2]&0xFF]+=1
        qw['packed']+=nloop*nreg; j+=nloop*nreg*4
    elif flg==1: qw['reglist']+=(nloop*nreg+1)//2; j+=((nloop*nreg+1)//2)*4
    else:
        qw['image']+=nloop; H.append((hashlib.blake2b(struct.pack(f'<{nloop*4}I',*G[j:j+nloop*4])).hexdigest()[:16], nloop*16)); j+=nloop*4
print('gif tags', dict(cnt), {k:f"{v*16/1024:.0f}KB" for k,v in qw.items()})
print('A+D regs', {hex(k):v for k,v in regs.most_common(12)})

json.dump(H, open(sys.argv[3],'w'))
