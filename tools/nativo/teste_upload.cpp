// Teste do upload (IMAGE) do GS espelho: o laco rapido por formato (imagemDe) contra a escrita texel a texel (escreve),
// 200 uploads aleatorios em 13 formatos, cada um em dois pedacos. Sem GL e sem dados do jogo. Saida esperada: ruins 0 de 200.
#include "runtime/nativo/gs_proprio.h"
#include <cstdio>
#include <random>
using namespace nativo::proprio;
int main(){ Fn fn; Programa gl; Gs a(fn, gl), b(fn, gl); std::mt19937 r(5); for(size_t i=0;i<a.vram.size();++i) a.vram[i]=b.vram[i]=uint8_t(r());
 const uint32_t psms[]={0x00,0x01,0x02,0x0A,0x13,0x14,0x1B,0x24,0x2C,0x30,0x31,0x32,0x3A}; int ruins=0;
 for(int k=0;k<200;++k){ uint32_t psm=psms[k%13], bp=r()%0x3000, bw=1+r()%10, x=r()%200, y=r()%200, w=1+r()%150, h=1+r()%90;
  uint32_t bpp=Gs::bitsPorPixel(psm); std::vector<uint8_t> d((size_t(w)*h*bpp+7)/8+16); for(auto&c:d) c=uint8_t(r()); if(k%3==0) d.assign(d.size(),0);
  a.reg(nativo::BITBLTBUF,(uint64_t(bp)<<32)|(uint64_t(bw)<<48)|(uint64_t(psm)<<56)); a.reg(nativo::TRXPOS,(uint64_t(x)<<32)|(uint64_t(y)<<48)); a.reg(nativo::TRXREG,w|(uint64_t(h)<<32)); a.reg(nativo::TRXDIR,0);
  size_t tot=(size_t(w)*h*bpp+7)/8; size_t meio=(tot/2)&~size_t(15); a.imagem(d.data(),meio); a.imagem(d.data()+meio,tot-meio);
  for(uint64_t q=0;q<uint64_t(w)*h;++q){ uint64_t bb=q*bpp; uint32_t v=0; if(bpp==4) v=(d[bb>>3]>>(bb&4))&15; else for(uint32_t j=0;j<bpp/8;++j) v|=uint32_t(d[(bb>>3)+j])<<(8*j); b.escreve(psm,bp,bw,x+q%w,y+q/w,v);} 
  if(a.vram!=b.vram){++ruins; std::printf("difere psm %x\n",psm); a.vram=b.vram;} }
 std::printf("ruins %d de 200\n",ruins);}
