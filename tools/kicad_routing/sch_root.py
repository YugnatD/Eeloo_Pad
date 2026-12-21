import re, uuid
U=lambda: str(uuid.uuid4())
def blk(s,ref):
    i=s.find(f'(property "Reference" "{ref}"'); st=s.rfind('\n\t(symbol\n',0,i)+1; en=s.find('\n\t)\n',i)+4; return st,en,s[st:en]
def setfield(b,name,val):
    if f'(property "{name}" ' in b: return re.sub(r'\(property "%s" "[^"]*"'%re.escape(name),'(property "%s" "%s"'%(name,val),b,1)
    i=b.find('\n\t\t(pin ')
    if i<0: i=b.find('\n\t\t(instances')
    prop=f'\n\t\t(property "{name}" "{val}"\n\t\t\t(at 0 0 0)\n\t\t\t(hide yes)\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)'
    return b[:i]+prop+b[i:]
def clone(tpl,ref,val,x,y,rot,fields):
    b=re.sub(r'\(at [-\d.]+ [-\d.]+ \d+\)\n\t\t\(unit','(at %g %g %d)\n\t\t(unit'%(x,y,rot),tpl,1)
    b=re.sub(r'(\(property "Reference" "[^"]*"\n\t\t\t)\(at [-\d.]+ [-\d.]+ \d+\)',lambda m:m.group(1)+'(at %g %g 0)'%(x+2.54,y-1.27),b,1)
    b=re.sub(r'(\(property "Value" "[^"]*"\n\t\t\t)\(at [-\d.]+ [-\d.]+ \d+\)',lambda m:m.group(1)+'(at %g %g 0)'%(x+2.54,y+1.27),b,1)
    b=re.sub(r'(\(property "(?!Reference|Value)[^"]*" "[^"]*"\n\t\t\t)\(at [-\d.]+ [-\d.]+ \d+\)',lambda m:m.group(1)+'(at %g %g 0)'%(x,y),b)
    b=re.sub(r'\(property "Reference" "[^"]*"','(property "Reference" "%s"'%ref,b,1); b=re.sub(r'\(reference "[^"]*"\)','(reference "%s")'%ref,b)
    b=re.sub(r'\(property "Value" "[^"]*"','(property "Value" "%s"'%val,b,1)
    for k,v in fields.items(): b=setfield(b,k,v)
    return re.sub(r'\(uuid "[0-9a-f-]+"\)',lambda m:'(uuid "%s")'%U(),b)
def label(name,x,y,ang):
    j='left bottom' if ang==0 else 'right bottom'
    return f'\t(label "{name}"\n\t\t(at {x:g} {y:g} {ang})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {j})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n'
allsch=''.join(open(f).read() for f in ('Eeloo_Pad.kicad_sch','uC1.kicad_sch','control_module.kicad_sch','seg_4x14_module.kicad_sch','navball_module.kicad_sch'))
pw=[max(int(u) for u in re.findall(r'"#PWR(\d+)"',allsch+open('new/control_module.kicad_sch').read()))+1]
def power(s,name,x,y,rot=None):
    for m in re.finditer(r'\n\t\(symbol\n\t\t\(lib_id "power:%s"\)'%re.escape(name),s):
        st=m.start()+1; en=s.find('\n\t)\n',st)+4; t=s[st:en]; break
    n=pw[0]; pw[0]+=1
    t=re.sub(r'\(at [-\d.]+ [-\d.]+ (\d+)\)',lambda m:'(at %g %g %s)'%(x,y,m.group(1) if rot is None else rot),t)
    t=re.sub(r'\(reference "[^"]+"\)','(reference "#PWR%03d")'%n,t); t=re.sub(r'\(property "Reference" "[^"]+"','(property "Reference" "#PWR%03d"'%n,t)
    return re.sub(r'\(uuid "[0-9a-f-]+"\)',lambda m:'(uuid "%s")'%U(),t)
def insert(s,txt):
    a=s.rfind('\n\t(sheet_instances');
    if a<0: a=s.rfind('\n\t(embedded_fonts')
    return s[:a]+'\n'+txt+s[a:]
# ---------- ROOT ----------
s=open('Eeloo_Pad.kicad_sch').read()
LC={'R123':('C4190','UNI-ROYAL','0603WAF2201T5E'),'R134':('C22978','UNI-ROYAL','0603WAF3301T5E'),'R131':('C25962','UNI-ROYAL','0603WAF2492T5E'),'R130':('C25803','UNI-ROYAL','0603WAF1003T5E'),
    'C112':('C13585','Samsung','CL31A106KBHNNNE'),'C113':('C13585','Samsung','CL31A106KBHNNNE'),'C114':('C14663','YAGEO','CC0603KRX7R9BB104'),'C115':('C14663','YAGEO','CC0603KRX7R9BB104'),'C120':('C14663','YAGEO','CC0603KRX7R9BB104'),
    'C116':('C15849','Samsung','CL10A105KB8NNNC'),'C117':('C12891','Samsung','CL31A226KAHNNNE'),'C118':('C12891','Samsung','CL31A226KAHNNNE'),'C119':('C12891','Samsung','CL31A226KAHNNNE'),
    'C121':('C2836437','KNSCHA','RVE100UF35V67RV0072'),'D11':('C8678','MDD','SS34'),'D12':('C19077576','hongjiacheng','SMBJ20CA'),'D13':('C18199181','hongjiacheng','SS54B'),
    'F2':('C960026','BHFUSE','BSMD1812-200-30V'),'L2':('C128691','SXN','SMMS0630-8R2M'),'U12':('C841384','Texas Instruments','LMR33630ADDAR')}
for ref,(l,mf,mpn) in LC.items():
    st,en,b=blk(s,ref)
    b=setfield(b,'LCSC Part',l); b=setfield(b,'Manufacturer_Name',mf); b=setfield(b,'Manufacturer_Part_Number',mpn)
    if ref=='F2': b=re.sub(r'\(property "Value" "[^"]*"','(property "Value" "2A 30V"',b,1)
    if ref in ('C117','C118','C119'): b=re.sub(r'\(property "Value" "[^"]*"','(property "Value" "22uF 25V"',b,1)
    s=s[:st]+b+s[en:]
# C122 (4th 22uF on V5_DC) cloned from C119 + V5_DC label + GND
st,en,c119=blk(s,'C119')
add=clone(c119,'C122','22uF 25V',292.1,111.76,0,{'LCSC Part':'C12891','Manufacturer_Name':'Samsung','Manufacturer_Part_Number':'CL31A226KAHNNNE','Description':'buck output cap (4th, per TI table 9-2)'})
add+=f'\t(label "V5_DC"\n\t\t(at 292.1 107.95 90)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n'
add+=power(s,'GND',292.1,115.57)
# Test points TP6 VBUS, TP7 +12V (TestPoint lib symbol copied from uC1)
u=open('uC1.kicad_sch').read()
i=u.find('\t\t(symbol "Connector:TestPoint"'); d=0; j=i
while True:
    ch=u[j]
    if ch=='(':d+=1
    elif ch==')':
        d-=1
        if d==0:break
    j+=1
tpsym=u[i:j+1]
if '(symbol "Connector:TestPoint"' not in s:
    li=s.find('\t(lib_symbols\n')+len('\t(lib_symbols\n'); s=s[:li]+tpsym+'\n'+s[li:]
st,en,tp1=blk(u,'TP1')
tp1=re.sub(r'\(instances.*?\n\t\t\)\n',lambda m:'',tp1,flags=re.S)  # rebuild instances for root
inst_root=re.search(r'\(instances\n\t\t\t\(project "Eeloo_Pad"\n\t\t\t\t\(path "(/[0-9a-f-]+)"',c119).group(1)
def tp(ref,val,x,y,netlabel=None,pwr=None):
    b=clone(tp1,ref,val,x,y,0,{'Description':'test point'})
    b=b.replace('\n\t)\n',f'\n\t\t(instances\n\t\t\t(project "Eeloo_Pad"\n\t\t\t\t(path "{inst_root}"\n\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n') if '(instances' not in b else b
    out=b
    if netlabel: out+=label(netlabel,x,y,0)
    if pwr: out+=power(s,pwr,x,y)
    return out
add+=tp('TP6','VBUS',147.32,124.46,netlabel='VBUS')+tp('TP7','+12V',154.94,124.46,pwr='+12V')
s=insert(s,add)
open('new/Eeloo_Pad.kicad_sch','w').write(s)
# ---------- uC1 ----------
u=open('uC1.kicad_sch').read()
st,en,tp1=blk(u,'TP1')
m=re.search(r'\(at ([-\d.]+) ([-\d.]+) (\d+)\)\n\t\t\(unit',tp1); x1,y1=float(m.group(1)),float(m.group(2))
b4=clone(tp1,'TP4','RUN',x1+30.48,y1,0,{'Description':'test point (RUN / reset for SWD probe)'})+label('RUN',x1+30.48,y1,0)
b5=clone(tp1,'TP5','+3V3',x1+40.64,y1,0,{'Description':'test point'})+label('+3.3V',x1+40.64,y1,0)
u=insert(u,b4+b5)
open('new/uC1.kicad_sch','w').write(u)
print('TP1 at',x1,y1,'pwr next',pw[0])
