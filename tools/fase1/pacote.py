# Mostra as tags de DMA e os VIFcodes da lista de desenho de um quadro, a partir da n-esima execucao do VU1.
import sys, struct
ram=open(sys.argv[1],'rb').read(); alvo=int(sys.argv[2]); quantas=int(sys.argv[3])
u32=lambda a: struct.unpack_from('<I', ram, a & 0x1FFFFFF)[0]
u64=lambda a: struct.unpack_from('<Q', ram, a & 0x1FFFFFF)[0]
NOMES={0:'NOP',1:'STCYCL',2:'OFFSET',3:'BASE',4:'ITOP',5:'STMOD',6:'MSKPATH3',7:'MARK',0x10:'FLUSHE',0x11:'FLUSH',0x13:'FLUSHA',0x14:'MSCAL',0x15:'MSCALF',0x17:'MSCNT',0x20:'STMASK',0x30:'STROW',0x31:'STCOL',0x4A:'MPG',0x50:'DIRECT',0x51:'DIRECTHL'}
FMT={0:'S-32',1:'S-16',2:'S-8',4:'V2-32',5:'V2-16',6:'V2-8',8:'V3-32',9:'V3-16',10:'V3-8',12:'V4-32',13:'V4-16',14:'V4-8',15:'V4-5'}
def vc(c):
    cmd=(c>>24)&0x7F; imm=c&0xFFFF; num=(c>>16)&0xFF
    if cmd>=0x60: return f'UNPACK {FMT.get(cmd&0xF,hex(cmd&0xF))} n={num} addr={imm&0x3FF}{" +TOPS" if imm&0x8000 else ""}{" usn" if imm&0x4000 else ""}'
    return f'{NOMES.get(cmd,hex(cmd))} imm={hex(imm)} num={num}'
a=u32(0x754C80); stack=[]; n=0; runs=0; mostrar=0
TIPO=['REFE','CNT','NEXT','REF','REFS','CALL','RET','END']
while n<3_000_000:
    n+=1; tag=u64(a); qwc=tag&0xFFFF; tid=(tag>>28)&7; addr=(tag>>32)&0x7FFFFFFF; c0=u32(a+8); c1=u32(a+12)
    for c in (c0,c1):
        if ((c>>24)&0x7F) in (0x14,0x15,0x17): runs+=1
    if runs>=alvo and mostrar<quantas:
        mostrar+=1
        dados=a+16 if tid in (1,2,5,6,7) else addr
        print(f'{a:08x} {TIPO[tid]:5s} qwc={qwc:4d} dados@{dados:08x} | {vc(c0)} | {vc(c1)}')
    if tid==1: a=a+16+qwc*16
    elif tid==2: a=addr
    elif tid in (3,4): a+=16
    elif tid==5: stack.append(a+16+qwc*16); a=addr
    elif tid==6:
        if not stack: break
        a=stack.pop()
    else: break
