import re, uuid
U=lambda: str(uuid.uuid4())
s=open('orig_cm.kicad_sch').read()
rp=open('rpot.txt').read().replace('(symbol "R_Potentiometer"','(symbol "Device:R_Potentiometer"',1)
rp='\n'.join('\t'+l for l in rp.split('\n'))
if '(symbol "Device:R_Potentiometer"' not in s:
    li=s.find('\t(lib_symbols\n')+len('\t(lib_symbols\n'); s=s[:li]+rp+'\n'+s[li:]
def blk(ref):
    i=s.find(f'(property "Reference" "{ref}"'); st=s.rfind('\n\t(symbol\n',0,i)+1; en=s.find('\n\t)\n',i)+4; return st,en,s[st:en]
st,en,b=blk('J11'); s=s[:st]+b.replace('(dnp no)','(dnp yes)',1)+s[en:]
st,en,t=blk('R59')
X,Y=152.4,99.06
b=t.replace('(lib_id "Device:R")','(lib_id "Device:R_Potentiometer")')
b=re.sub(r'\(at [-\d.]+ [-\d.]+ \d+\)\n\t\t\(unit','(at %g %g 180)\n\t\t(unit'%(X,Y),b,1)
b=re.sub(r'(\(property "Reference" "[^"]*"\n\t\t\t)\(at [-\d.]+ [-\d.]+ \d+\)',lambda m:m.group(1)+'(at %g %g 0)'%(X+2.0,Y-1.27),b,1)
b=re.sub(r'(\(property "Value" "[^"]*"\n\t\t\t)\(at [-\d.]+ [-\d.]+ \d+\)',lambda m:m.group(1)+'(at %g %g 0)'%(X+2.0,Y+1.27),b,1)
b=re.sub(r'(\(property "(?!Reference|Value)[^"]*" "[^"]*"\n\t\t\t)\(at [-\d.]+ [-\d.]+ \d+\)',lambda m:m.group(1)+'(at %g %g 0)'%(X,Y),b)
b=re.sub(r'\(property "Reference" "[^"]*"','(property "Reference" "RV1"',b,1); b=re.sub(r'\(reference "[^"]*"\)','(reference "RV1")',b)
b=re.sub(r'\(property "Value" "[^"]*"','(property "Value" "10k slide 60mm"',b,1)
def setf(b,name,val):
    if f'(property "{name}" ' in b: return re.sub(r'\(property "%s" "[^"]*"'%re.escape(name),'(property "%s" "%s"'%(name,val),b,1)
    i=b.find('\n\t\t(pin ')
    return b[:i]+f'\n\t\t(property "{name}" "{val}"\n\t\t\t(at {X:g} {Y:g} 0)\n\t\t\t(hide yes)\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)'+b[i:]
for k,v in (('Footprint','Eeloo_Pad:Slider_60mm_ALPS-RS60112_Bourns-PTA6043'),('Description','Throttle slider on board: ALPS RS60112A6A0C (dual, gangs paralleled) or Bourns PTA6043-2015DPB103'),('Manufacturer_Name','ALPS Alpine'),('Manufacturer_Part_Number','RS60112A6A0C'),('Mouser','688-RS60112A6A0C'),('Alt_Part','Bourns PTA6043-2015DPB103 (LCSC C17555413)'),('LCSC Part','')):
    b=setf(b,k,v)
b=re.sub(r'(\(pin "2"\n\t\t\t\(uuid "[0-9a-f-]+"\)\n\t\t\))',r'\1\n\t\t(pin "3"\n\t\t\t(uuid "X")\n\t\t)',b,1)
b=re.sub(r'\(uuid "[0-9a-fX-]+"\)',lambda m:'(uuid "%s")'%U(),b)
def label(name,x,y,ang,just):
    return f'\t(label "{name}"\n\t\t(at {x:g} {y:g} {ang})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n'
m=re.search(r'\n\t\(symbol\n\t\t\(lib_id "power:GND"\)',s); gs=m.start()+1; ge=s.find('\n\t)\n',gs)+4; g=s[gs:ge]
allp=''.join(open(f'/home/tanguy/Desktop/Eeloo_Pad/Kicad/{f}').read() for f in ('Eeloo_Pad.kicad_sch','control_module.kicad_sch','uC1.kicad_sch','seg_4x14_module.kicad_sch','navball_module.kicad_sch'))
n=max(int(x) for x in re.findall(r'"#PWR(\d+)"',allp))+1
g=re.sub(r'\(at [-\d.]+ [-\d.]+ (\d+)\)',lambda mm:'(at %g %g %s)'%(X,Y+3.81,mm.group(1)),g)
g=re.sub(r'\(reference "[^"]+"\)','(reference "#PWR%03d")'%n,g); g=re.sub(r'\(property "Reference" "[^"]+"','(property "Reference" "#PWR%03d"'%n,g)
g=re.sub(r'\(uuid "[0-9a-f-]+"\)',lambda mm:'(uuid "%s")'%U(),g)
add=b+label('THROTTLE_IN',X-3.81,Y,180,'right bottom')+label('+3.3V',X,Y-3.81,90,'left bottom')+g
a=s.rfind('\n\t(sheet_instances')
assert a>0
s=s[:a]+'\n'+add+s[a:]
open('control_module.kicad_sch','w').write(s); print('ok, balance',s.count('(')-s.count(')'))
