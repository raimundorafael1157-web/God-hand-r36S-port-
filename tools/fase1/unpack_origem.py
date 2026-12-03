# De onde vem cada UNPACK (dados de vertice) da lista de desenho: de um REF (dados fora da cadeia, num endereco fixo
# do modelo) ou de dentro da cadeia (CNT/NEXT/CALL, montado no quadro). Compara os enderecos REF entre dois dumps.
import sys, struct, collections, hashlib
def load(p):
    return open(p,'rb').read()
def walk(ram, buf=0):
    u32=lambda a: struct.unpack_from('<I', ram, a & 0x1FFFFFF)[0]
    u64=lambda a: struct.unpack_from('<Q', ram, a & 0x1FFFFFF)[0]
    head=u32(0x754C80+buf*0x80)
    segs=[]  # (tipo, endereco dos dados, qwc, codes)
    a=head; stack=[]; n=0
    while n<3_000_000:
        n+=1; tag=u64(a); qwc=tag&0xFFFF; tid=(tag>>28)&7; addr=(tag>>32)&0x7FFFFFFF; codes=(u32(a+8),u32(a+12))
        if tid==1: segs.append(('CNT',a+16,qwc,codes)); a=a+16+qwc*16
        elif tid==2: segs.append(('NEXT',a+16,qwc,codes)); a=addr
        elif tid in (3,4): segs.append(('REF',addr,qwc,codes)); a+=16
        elif tid==5: segs.append(('CALL',a+16,qwc,codes)); stack.append(a+16+qwc*16); a=addr
        elif tid==6:
            segs.append(('RET',a+16,qwc,codes))
            if not stack: break
            a=stack.pop()
        elif tid==0: segs.append(('REFE',addr,qwc,codes)); break
        else: segs.append(('END',a+16,qwc,codes)); break
    return segs
def resumo(ram):
    segs=walk(ram)
    by=collections.Counter(); refs={}
    for t,addr,qwc,codes in segs:
        by[t]+=qwc*16
        if t=='REF' and qwc:
            refs[addr]=hashlib.blake2b(ram[addr&0x1FFFFFF:(addr&0x1FFFFFF)+qwc*16],digest_size=8).hexdigest()
    return by, refs
r1=load(sys.argv[1]); r2=load(sys.argv[2])
b1,f1=resumo(r1); b2,f2=resumo(r2)
tot=sum(b1.values())
print('bytes por tipo de tag (dump 1):', {k:f'{v/1024:.0f} KB' for k,v in b1.most_common()}, f'total {tot/1024:.0f} KB')
comuns=set(f1)&set(f2)
iguais=[a for a in comuns if f1[a]==f2[a]]
print(f'REF: {len(f1)} blocos no 1, {len(f2)} no 2, mesmos enderecos {len(comuns)}, mesmos bytes {len(iguais)}')
