import sys, struct, gzip
for p in sys.argv[1:]:
    d = open(p,'rb').read()
    ks, ka, rs = struct.unpack('<3I', d[8:20]); pg = struct.unpack('<I', d[36:40])[0]
    k = d[pg:pg+ks]
    s = k.find(b'\x1f\x8b\x08')
    kk = k if k.find(b'Linux version')>=0 else gzip.GzipFile(fileobj=__import__('io').BytesIO(k[s:])).read()
    j = kk.find(b'Linux version'); print("==", p.split('/')[-1], "kernel head", k[:8].hex(), "gz@", s)
    print("  ", kk[j:j+260].split(b'\n')[0].decode(errors='replace')[-90:])
    print("   skip_initramfs:", kk.count(b'skip_initramfs'), "want_initramfs:", kk.count(b'want_initramfs'))
    off = pg + ((ks+pg-1)//pg)*pg; raw = d[off:off+rs]; i=0; out=[]
    while raw[i:i+6]==b'070701':
        h=raw[i:i+110]; ns=int(h[94:102],16); fs=int(h[54:62],16); n=raw[i+110:i+110+ns-1].decode(); 
        dat_off=(i+110+ns+3)&~3; 
        if n=='.backup/.magisk': print("   .magisk config:", raw[dat_off:dat_off+fs].decode(errors='replace').replace('\n',' | '))
        out.append((n,fs)); i=(dat_off+fs+3)&~3
        if n=='TRAILER!!!': break
    print("   ramdisk:", out)
