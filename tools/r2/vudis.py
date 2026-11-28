#!/usr/bin/env python3
"""Desmontador simples do microcódigo VU1 (formato público da ISA do VU). Uso: vudis.py img.bin inicio fim"""
import sys, struct
BC="xyzw"
def dst(w): return "".join(c for i,c in enumerate("xyzw") if (w>>(24-i))&1)
UP={0x1c:"MULq",0x1d:"MAXi",0x1e:"MULi",0x1f:"MINIi",0x20:"ADDq",0x21:"MADDq",0x22:"ADDi",0x23:"MADDi",0x24:"SUBq",0x25:"MSUBq",0x26:"SUBi",0x27:"MSUBi",0x28:"ADD",0x29:"MADD",0x2a:"MUL",0x2b:"MAX",0x2c:"SUB",0x2d:"MSUB",0x2e:"OPMSUB",0x2f:"MINI"}
UPBC=["ADD","SUB","MADD","MSUB","MAX","MINI","MUL"]
SP={0x10:"ITOF0",0x11:"ITOF4",0x12:"ITOF12",0x13:"ITOF15",0x14:"FTOI0",0x15:"FTOI4",0x16:"FTOI12",0x17:"FTOI15",0x1c:"MULAq",0x1d:"ABS",0x1e:"MULAi",0x1f:"CLIP",0x20:"ADDAq",0x21:"MADDAq",0x22:"ADDAi",0x23:"MADDAi",0x24:"SUBAq",0x25:"MSUBAq",0x26:"SUBAi",0x27:"MSUBAi",0x28:"ADDA",0x29:"MADDA",0x2a:"MULA",0x2c:"SUBA",0x2d:"MSUBA",0x2e:"OPMULA",0x2f:"NOP"}
SPBC={0:"ADDA",1:"SUBA",2:"MADDA",3:"MSUBA",6:"MULA"}
def upper(w):
    op=w&0x3f; ft=(w>>16)&31; fs=(w>>11)&31; fd=(w>>6)&31; d=dst(w)
    if op<0x1c:
        return f"{UPBC[op>>2]}{BC[op&3]}.{d} vf{fd}, vf{fs}, vf{ft}{BC[op&3]}"
    if op>=0x3c:
        s=(fd<<2)|(op&3)
        if s<0x10 or 0x18<=s<0x1c:
            b=s>>2 if s<0x10 else 6
            return f"{SPBC[b]}{BC[s&3]}.{d} ACC, vf{fs}, vf{ft}{BC[s&3]}"
        n=SP.get(s,f"?sp{s:x}")
        if n=="NOP": return "NOP"
        if n=="CLIP": return f"CLIPw.xyz vf{fs}, vf{ft}w"
        if n.startswith(("ITOF","FTOI","ABS")): return f"{n}.{d} vf{ft}, vf{fs}"
        if n.endswith(("q","i")): return f"{n}.{d} ACC, vf{fs}, {n[-1].upper()}"
        return f"{n}.{d} ACC, vf{fs}, vf{ft}"
    n=UP.get(op,f"?up{op:x}")
    if n[-1] in "qi" and n not in ("MINI",): return f"{n}.{d} vf{fd}, vf{fs}, {n[-1].upper()}"
    return f"{n}.{d} vf{fd}, vf{fs}, vf{ft}"
L2={0x30:"MOVE",0x31:"MR32",0x34:"LQI",0x35:"SQI",0x36:"LQD",0x37:"SQD",0x38:"DIV",0x39:"SQRT",0x3a:"RSQRT",0x3b:"WAITQ",0x3c:"MTIR",0x3d:"MFIR",0x3e:"ILWR",0x3f:"IWWR",0x40:"RNEXT",0x41:"RGET",0x42:"RINIT",0x43:"RXOR",0x64:"MFP",0x68:"XTOP",0x69:"XITOP",0x6c:"XGKICK",0x70:"ESADD",0x71:"ERSADD",0x72:"ELENG",0x73:"ERLENG",0x74:"EATANxy",0x75:"EATANxz",0x76:"ESUM",0x78:"ESQRT",0x79:"ERSQRT",0x7a:"ERCPR",0x7b:"WAITP",0x7c:"ESIN",0x7d:"EATAN",0x7e:"EEXP"}
LO={0x00:"LQ",0x01:"SQ",0x04:"ILW",0x05:"ISW",0x08:"IADDIU",0x09:"ISUBIU",0x10:"FCEQ",0x11:"FCSET",0x12:"FCAND",0x13:"FCOR",0x14:"FSEQ",0x15:"FSSET",0x16:"FSAND",0x17:"FSOR",0x18:"FMEQ",0x1a:"FMAND",0x1b:"FMOR",0x1c:"FCGET",0x20:"B",0x21:"BAL",0x24:"JR",0x25:"JALR",0x28:"IBEQ",0x29:"IBNE",0x2c:"IBLTZ",0x2d:"IBGTZ",0x2e:"IBLEZ",0x2f:"IBGEZ"}
def s11(w): v=w&0x7ff; return v-0x800 if v&0x400 else v
def lower(w,pc):
    op=w>>25; it=(w>>16)&31; is_=(w>>11)&31; id_=(w>>6)&31; d=dst(w)
    fsf="xyzw"[(w>>21)&3]; ftf="xyzw"[(w>>23)&3]
    if op==0x40:
        f=w&0x3f
        if f==0x30: return f"IADD vi{id_}, vi{is_}, vi{it}"
        if f==0x31: return f"ISUB vi{id_}, vi{is_}, vi{it}"
        if f==0x32: v=id_-32 if id_&16 else id_; return f"IADDI vi{it}, vi{is_}, {v}"
        if f==0x34: return f"IAND vi{id_}, vi{is_}, vi{it}"
        if f==0x35: return f"IOR vi{id_}, vi{is_}, vi{it}"
        if f>=0x3c:
            n=L2.get((id_<<2)|(f&3),f"?l2{(id_<<2)|(f&3):x}")
            if n in("MOVE","MR32"): return f"{n}.{d} vf{it}, vf{is_}"
            if n in("LQI","LQD"): return f"{n}.{d} vf{it}, (vi{is_}{'++' if n=='LQI' else '--'})"
            if n in("SQI","SQD"): return f"{n}.{d} vf{is_}, (vi{it}{'++' if n=='SQI' else '--'})"
            if n=="DIV": return f"DIV Q, vf{is_}{fsf}, vf{it}{ftf}"
            if n=="SQRT": return f"SQRT Q, vf{it}{ftf}"
            if n=="RSQRT": return f"RSQRT Q, vf{is_}{fsf}, vf{it}{ftf}"
            if n=="MTIR": return f"MTIR vi{it}, vf{is_}{fsf}"
            if n=="MFIR": return f"MFIR.{d} vf{it}, vi{is_}"
            if n in("ILWR","IWWR"): return f"{n}.{d} vi{it}, (vi{is_})"
            if n=="XGKICK": return f"XGKICK vi{is_}"
            if n in("XTOP","XITOP"): return f"{n} vi{it}"
            if n=="MFP": return f"MFP.{d} vf{it}, P"
            if n in ("WAITQ","WAITP","NOP"): return n
            if n.startswith("E"): return f"{n} P, vf{is_}" + (fsf if n in("ESQRT","ERSQRT","ERCPR","ESIN","EATAN","EEXP") else "")
            return f"{n} vf{it} vf{is_}"
        return f"?lo40 {f:x}"
    n=LO.get(op)
    if n is None: return f"?lo{op:x}"
    if n=="LQ": return f"LQ.{d} vf{it}, {s11(w)}(vi{is_})"
    if n=="SQ": return f"SQ.{d} vf{is_}, {s11(w)}(vi{it})"
    if n in("ILW","ISW"): return f"{n}.{d} vi{it}, {s11(w)}(vi{is_})"
    if n in("IADDIU","ISUBIU"): return f"{n} vi{it}, vi{is_}, {((w>>10)&0x7800)|(w&0x7ff)}"
    if n in("B","BAL","IBEQ","IBNE","IBLTZ","IBGTZ","IBLEZ","IBGEZ"):
        t=pc+8+s11(w)*8
        if n=="B": return f"B 0x{t:04x}"
        if n=="BAL": return f"BAL vi{it}, 0x{t:04x}"
        if n in("IBEQ","IBNE"): return f"{n} vi{it}, vi{is_}, 0x{t:04x}"
        return f"{n} vi{is_}, 0x{t:04x}"
    if n in("JR","JALR"): return f"{n} vi{is_}" + (f", vi{it}" if n=="JALR" else "")
    if n.startswith("FC") or n.startswith("FS") or n.startswith("FM"):
        if n in("FMEQ","FMAND","FMOR"): return f"{n} vi{it}, vi{is_}"
        if n=="FCGET": return f"FCGET vi{it}"
        return f"{n} 0x{w&0xffffff:x}" if n.startswith("FC") else f"{n} vi{it}, 0x{((w>>10)&0x800)|(w&0x7ff):x}"
    return n
def main():
    img=open(sys.argv[1],'rb').read(); a=int(sys.argv[2],16); b=int(sys.argv[3],16)
    for pc in range(a,b,8):
        lo,hi=struct.unpack_from("<II",img,pc)
        flags="".join(f for f,bit in (("I",63),("E",62),("M",61),("D",60),("T",59)) if (hi>>(bit-32))&1)
        u=upper(hi)
        l=f"LOI {struct.unpack('<f',struct.pack('<I',lo))[0]:.6g}" if (hi>>31)&1 else lower(lo,pc)
        print(f"{pc:04x} {flags:2} {u:38} {l}")
main()
