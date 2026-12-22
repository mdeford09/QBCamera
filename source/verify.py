"""Static checks. Run from the package root with a folder of reference files."""
from pathlib import Path
import hashlib, sys, pefile, re, struct
base=Path(sys.argv[1])
src=Path('source/camera.c').read_text()
def image(name,tag,ts,size):
    b=(base/name).read_bytes()
    assert re.search(tag+r'\[\]="'+hashlib.sha256(b).hexdigest()+'"',src)
    p=pefile.PE(data=b,fast_load=True)
    assert p.FILE_HEADER.TimeDateStamp==ts and p.OPTIONAL_HEADER.SizeOfImage==size
    assert p.FILE_HEADER.Machine==0x8664
    return p
exe=image('QuantumBreak.exe','exeHash',0x5808b16e,0x1316000)
exe.parse_data_directories(directories=[1,5])
img=exe.OPTIONAL_HEADER.ImageBase
iat={i.address-img:(d.dll,i.name) for d in exe.DIRECTORY_ENTRY_IMPORT for i in d.imports}
reloc={i.rva for b in exe.DIRECTORY_ENTRY_BASERELOC for i in b.entries if i.type==10}
for k in ('WORLD','PRESENT'):
    r=int(re.search(k+r'_RVA (0x[0-9a-f]+)',src)[1],0)
    name=re.search(k+r'_SYM "(.+)"',src)[1].encode()
    assert iat[r]==(b'renderer_x64_f.dll',name)
    assert not exe.get_section_by_rva(r).IMAGE_SCN_MEM_EXECUTE
    assert r%8==0 and r>>12==0xa82
    print(k,hex(r),name.decode())
for vt,target,offset,typ in [(0xb1d420,0x3abc20,0,b'PlayerCamera'),(0xb1d430,0x3ae660,80,b'PlayerCamera'),
                             (0xb4af20,0x541690,0,b'WeaponFeature'),(0xb4af58,0x543620,8,b'WeaponFeature')]:
    assert vt in reloc and exe.get_qword_at_rva(vt)==img+target
    col=exe.get_qword_at_rva(vt-8)-img
    assert exe.get_dword_at_rva(col+4)==offset
    assert exe.get_string_at_rva(exe.get_dword_at_rva(col+12)+16)==b'.?AV'+typ+b'@@'
    print(typ.decode(),hex(vt),offset)
mouse=image('QBMouseFix.asi','mouseHash',0x6adb33ab,0x42000)
for off,op,dest in [(0x3af6,'f048ff05',0x390e0),(0x310f,'48872d',0x390e0),(0x3510,'f0480105',0x390f0),(0x3521,'f0480105',0x390f8),(0x34ec,'f048ff05',0x390d0),
                     (0x35a2,'0fb605',0x390c1),(0x4370,'0fb605',0x3b350)]:
    pre=bytes.fromhex(op);data=mouse.get_data(off,len(pre)+4)
    assert data.startswith(pre) and off+len(data)+struct.unpack('<i',data[-4:])[0]==dest
    assert mouse.get_section_by_rva(dest).IMAGE_SCN_MEM_WRITE
print('Mouse counters including game-world updates checked')
asi=pefile.PE('QBCamera.asi')
assert asi.FILE_HEADER.Machine==0x8664 and asi.FILE_HEADER.Characteristics&0x2000 and asi.DIRECTORY_ENTRY_BASERELOC
assert not any(s.IMAGE_SCN_MEM_WRITE and s.IMAGE_SCN_MEM_EXECUTE for s in asi.sections)
names={i.name for d in asi.DIRECTORY_ENTRY_IMPORT for i in d.imports}
assert {b'VirtualProtect',b'ReadProcessMemory',b'GetProcAddress',b'BCryptHashData'}<=names
assert not {b'OpenProcess',b'WriteProcessMemory',b'RegisterRawInputDevices',b'GetRawInputData'}&names
assert not any(b'd3d' in d.dll.lower() or b'dxgi' in d.dll.lower() for d in asi.DIRECTORY_ENTRY_IMPORT)
assert all(i[1] in asi.__data__[:] for r,i in iat.items() if r in (0xa82f78,0xa82fc0))
assert asi.OPTIONAL_HEADER.SizeOfImage<3*1024*1024
assert b'QBCamera 1.0.0' in asi.__data__[:]
print('Windows x64 DLL imports, relocations and section permissions OK')
dlls=Path(sys.argv[2]) if len(sys.argv)>2 else base
base=dlls
render=image('renderer_x64_f.dll','renderHash',0x5808affa,0x768000)
rl=image('rl_x64_f.dll','rlHash',0x5808afc3,0x3b1000)
render.parse_data_directories(directories=[0])
rl.parse_data_directories(directories=[0])
rex={s.name:s.address for s in render.DIRECTORY_ENTRY_EXPORT.symbols}
mex={s.name:s.address for s in rl.DIRECTORY_ENTRY_EXPORT.symbols}
assert rex[iat[0xa82f78][1]]==0xdf290 and rex[iat[0xa82fc0][1]]==0xdf130
assert mex[b'??0PerspectiveView@m@@QEAA@AEBV01@@Z']==0xa44f0
def target(pe,rva):
    data=pe.get_data(rva,5)
    assert data[0] in (0xe8,0xe9)
    return rva+5+struct.unpack_from('<i',data,1)[0]
assert target(render,0xdf321)==0xdd420 and target(render,0xdf2c3)==0xde9b0
assert target(render,0xde9e9)==0x152a60 and target(render,0x152a74)==0x10b3e0
assert target(render,0x152a83)==0x1a330 and target(render,0x152a99)==0x1a5e0
assert target(rl,0xa468e)==0xa5e40 and target(rl,0xa470d)==0x97650
assert target(rl,0xa4797)==0x985a0
for adr in (0xdd42a,0x10b3e0):
    # These two specific compiler-generated copies move the 88 double fields
    # from the const View into separate render structures and copy zoom last.
    buf=render.get_data(adr,0x490)
    off=0
    for disp in range(16,0x2d0,8):
        val=struct.pack('<B',disp) if disp<128 else struct.pack('<I',disp)
        instr=(b'\x48\x8b\x42' if disp<128 else b'\x48\x8b\x82')+val
        instr+=(b'\x48\x89\x41' if disp<128 else b'\x48\x89\x81')+val
        assert buf[off:off+len(instr)]==instr,(disp,off)
        off+=len(instr)
    assert buf[off:off+12]==bytes.fromhex('8b82d00200008981d0020000')
print('Both View copies cover 0x10 to 0x2cf plus the zoom float at 0x2d0')
print('DLL fingerprints, renderer entries, double transform layout and projection composition verified')
version=asi.VS_FIXEDFILEINFO[0]
assert version.FileVersionMS==0x10000 and version.FileVersionLS==0
info=asi.FileInfo[0][0].StringTable[0].entries
assert info[b'ProductVersion']==b'1.0.0' and info[b'OriginalFilename']==b'QBCamera.asi'
print('QBCamera 1.0.0 Windows version resource verified')
for header,digest in {
    'compare.h':'6d3a3f9cf8519f7c4d3471c16df1d940d1254711f8c9fb55fa053592cc5a15a1',
    'pose.h':'bc13d9ce6c56154a84144e9330bb36d6f691391fe9e9b2e609ff0a57206b7323',
    'measure.h':'77bd787a24658229173f45be2e40e73b5527d5ab2bea10e692be690ba50087b4',
}.items():
    assert hashlib.sha256((Path('source')/header).read_bytes()).hexdigest()==digest
print('0.8.3 detection, view math and measuring headers unchanged')
