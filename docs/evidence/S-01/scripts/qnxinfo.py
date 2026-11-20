"""Print the QNX_info and QNX_usage sections of ELF files (stdlib only; S-01 part 2). Usage: python3 -I -B qnxinfo.py FILE..."""
import sys
# Print an ELF file's QNX_info / QNX_usage section text (stdlib only).
import struct
def sections(p):
    b=open(p,'rb').read()
    assert b[:4]==b'\x7fELF' and b[4]==2
    shoff,=struct.unpack_from('<Q',b,0x28); shentsize,shnum,shstrndx=struct.unpack_from('<HHH',b,0x3a)
    sh=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*shentsize) for i in range(shnum)]
    so=sh[shstrndx][4]
    for s in sh:
        n=b[so+s[0]:b.index(b'\0',so+s[0])].decode()
        yield n,b[s[4]:s[4]+s[5]]
for p in sys.argv[1:]:
    print('== '+p.replace(__import__('os').path.expanduser('~'),'~'))
    for n,d in sections(p):
        if n.startswith('QNX_'):
            print('-- section',n); print(d.decode('latin-1').replace('\0','\n').strip())
