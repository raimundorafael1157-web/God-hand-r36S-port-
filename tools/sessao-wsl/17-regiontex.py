#!/usr/bin/env python3
# PS2X_GS_RASTER_REGIONTEX=1: REGION_CLAMP/REPEAT no caminho de textura comum (texelFetch no fragment shader), sem o
# SSBO de texturas. Os sprites de pós-processamento que leem um retângulo do próprio alvo deixam de ir para o compute
# (motivo 8), e com eles somem os flushes do motivo 1 (26 s em 100 s no R36H, build d3378bc5).
import sys
p = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc"
s = open(p, encoding="utf-8").read()

def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"esperava 1 ocorrência, achou {n}: {old[:70]!r}")
    s = s.replace(old, new)

rep("    static bool texSsbo()\n",
    "    // R2: PS2X_GS_RASTER_REGIONTEX=1: REGION_CLAMP/REPEAT no caminho de textura comum (texelFetch no fragment shader),\n"
    "    // sem o SSBO; os sprites que leem um retangulo do proprio alvo deixam de ir para o compute (motivo 8).\n"
    "    static bool regionTex()\n"
    "    {\n"
    "        static const bool v = [] { const char *e = std::getenv(\"PS2X_GS_RASTER_REGIONTEX\"); return e && *e == '1'; }();\n"
    "        return v;\n"
    "    }\n\n"
    "    static bool texSsbo()\n")

rep("            if (!texSsbo() && ((c.clamp & 3u) > 1u || ((c.clamp >> 2) & 3u) > 1u))\n"
    "                return 8; // REGION_CLAMP/REPEAT (o modo SSBO faz no shader)\n",
    "            if (!texSsbo() && !regionTex() && ((c.clamp & 3u) > 1u || ((c.clamp >> 2) & 3u) > 1u))\n"
    "                return 8; // REGION_CLAMP/REPEAT (o modo SSBO e o REGIONTEX fazem no shader)\n")

old_sample = """vec4 sampleTex(vec2 uv)
{
    if (uPool.w == 0)
        return texture(uTex, uv);
    vec2 t = uv * vec2(uPool.yz);
    if (uSamp.x == 0)
        return poolFetch(ivec2(floor(t)));
    t -= 0.5;
    ivec2 i = ivec2(floor(t));
    vec2 f = t - floor(t);
    return mix(mix(poolFetch(i), poolFetch(i + ivec2(1, 0)), f.x), mix(poolFetch(i + ivec2(0, 1)), poolFetch(i + ivec2(1, 1)), f.x), f.y);
}
"""
new_sample = """// uPool.w == 2 (PS2X_GS_RASTER_REGIONTEX): REGION_CLAMP/REPEAT lendo a textura comum por texelFetch
vec4 texFetchW(ivec2 c)
{
    c.x = wrapCoord(c.x, uSamp.y, uPool.y, uRegion.x, uRegion.y);
    c.y = wrapCoord(c.y, uSamp.z, uPool.z, uRegion.z, uRegion.w);
    return texelFetch(uTex, clamp(c, ivec2(0), uPool.yz - 1), 0);
}
vec4 fetchT(ivec2 c)
{
    if (uPool.w == 2)
        return texFetchW(c);
    return poolFetch(c);
}
vec4 sampleTex(vec2 uv)
{
    if (uPool.w == 0)
        return texture(uTex, uv);
    vec2 t = uv * vec2(uPool.yz);
    if (uSamp.x == 0)
        return fetchT(ivec2(floor(t)));
    t -= 0.5;
    ivec2 i = ivec2(floor(t));
    vec2 f = t - floor(t);
    return mix(mix(fetchT(i), fetchT(i + ivec2(1, 0)), f.x), mix(fetchT(i + ivec2(0, 1)), fetchT(i + ivec2(1, 1)), f.x), f.y);
}
"""
rep(old_sample, new_sample)

rep("            gl().Uniform4i(rDrawLoc[6], 0, 1, 1, 0);\n",
    "            const bool region = regionTex() && (r.wrapS > 1u || r.wrapT > 1u);\n"
    "            gl().Uniform4i(rDrawLoc[6], 0, static_cast<GLint>(r.texW), static_cast<GLint>(r.texH), region ? 2 : 0);\n"
    "            if (region)\n"
    "            {\n"
    "                gl().Uniform4i(rDrawLoc[7], r.linear ? 1 : 0, static_cast<GLint>(r.wrapS), static_cast<GLint>(r.wrapT), 0);\n"
    "                gl().Uniform4i(rDrawLoc[8], r.reg[0], r.reg[1], r.reg[2], r.reg[3]);\n"
    "            }\n")

open(p, "w", encoding="utf-8").write(s)
print("ok regiontex")
