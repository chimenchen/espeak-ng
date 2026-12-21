import struct, os
SRC = os.path.expanduser('~/espeak-ng/phsource/vowel')
OUT = SRC

def modify(src_name, dst_name, f2_factor=0.88, f3_factor=0.95):
    b = bytearray(open(os.path.join(SRC, src_name), 'rb').read())
    id1, id2 = struct.unpack_from('<II', b, 0)
    nl = struct.unpack_from('<I', b, 8)[0]
    off = 12 + nl
    n, amp, maxy, tmp = struct.unpack_from('<4h', b, off)
    off += 8
    ft = 2 if id2 == 0x32515354 else (1 if id2 == 0x4b455354 else 0)
    for i in range(n):
        off += 40
        nx, markers, ampadj = struct.unpack_from('<3h', b, off)
        off += 6
        if ft == 2:
            off += 4
        for ix in range(9):
            fq, bw, pf, ph, pw, pr = struct.unpack_from('<6h', b, off)
            if ix == 2:
                nfq = int(round(fq * f2_factor)); npf = int(round(pf * f2_factor))
                struct.pack_into('<h', b, off, nfq)
                struct.pack_into('<h', b, off + 4, npf)
            elif ix == 3:
                nfq = int(round(fq * f3_factor)); npf = int(round(pf * f3_factor))
                struct.pack_into('<h', b, off, nfq)
                struct.pack_into('<h', b, off + 4, npf)
            off += 12
            if ft == 2:
                off += 6
        if ft > 0:
            off += 14 * 2
        off += nx * 2
    assert off == len(b), (src_name, off, len(b))
    open(os.path.join(OUT, dst_name), 'wb').write(bytes(b))

for src, dst in [
    ('a', 'ph_a'), ('i', 'ph_i'), ('u_bck', 'ph_u'), ('e', 'ph_e'),
    ('o', 'ph_o'), ('@', 'ph_@'), ('aa_2', 'ph_aa_2'), ('a_3', 'ph_a_3'),
]:
    if os.path.exists(os.path.join(SRC, src)):
        modify(src, dst)
        print('made', dst)
    else:
        print('missing', src)
