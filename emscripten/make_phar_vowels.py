#!/usr/bin/env python3
"""生成咽化（pharyngealized）元音表到 phsource/ipa/。

- a/i/u：沿用阿拉伯語的 dark vowel 表（aa_7 / ii_5 / u_7）複製；
- ə/e/o/A：由 @/e/o/a_3（及 aa_2）輕微降低 F2×0.94、F3×0.97 生成。
"""
import os, shutil, struct

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
VOW = os.path.join(ROOT, 'phsource', 'vowel')
DST = os.path.join(ROOT, 'phsource', 'ipa')
os.makedirs(DST, exist_ok=True)

def shift(src, dst, f2f=0.94, f3f=0.97):
    b = bytearray(open(os.path.join(VOW, src), 'rb').read())
    id1, id2 = struct.unpack_from('<II', b, 0)
    nl = struct.unpack_from('<I', b, 8)[0]
    off = 12 + nl
    n, amp, maxy, tmp = struct.unpack_from('<4h', b, off)
    off += 8
    ft = 2 if id2 == 0x32515354 else (1 if id2 == 0x4b455354 else 0)
    for _ in range(n):
        off += 40
        nx, markers, ampadj = struct.unpack_from('<3h', b, off)
        off += 6
        if ft == 2:
            off += 4
        for ix in range(9):
            fq, bw, pf, ph, pw, pr = struct.unpack_from('<6h', b, off)
            if ix == 2:
                struct.pack_into('<h', b, off, int(round(fq * f2f)))
                struct.pack_into('<h', b, off + 4, int(round(pf * f2f)))
            elif ix == 3:
                struct.pack_into('<h', b, off, int(round(fq * f3f)))
                struct.pack_into('<h', b, off + 4, int(round(pf * f3f)))
            off += 12
            if ft == 2:
                off += 6
        if ft > 0:
            off += 14 * 2
        off += nx * 2
    assert off == len(b), (src, off, len(b))
    open(os.path.join(DST, dst), 'wb').write(bytes(b))

# 複製阿拉伯語 dark vowel 表
for src, dst in [('aa_7', 'ph_a'), ('ii_5', 'ph_i')]:
    shutil.copyfile(os.path.join(VOW, src), os.path.join(DST, dst))
# 其他元音：輕微下調 F2/F3
for src, dst in [
    ('@', 'ph_at'), ('e', 'ph_e'), ('o', 'ph_o'), ('u_bck', 'ph_u'),
    ('a_3', 'ph_alpha'), ('aa_2', 'ph_aan'),
]:
    shift(src, dst)
print('generated', sorted(os.listdir(DST)))
