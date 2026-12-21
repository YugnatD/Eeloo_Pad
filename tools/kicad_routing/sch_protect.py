import re, uuid
U=lambda: str(uuid.uuid4())
s=open('control_module.kicad_sch').read()
analog=[('JOY_G_AXIS_X',86.36,124.46),('JOY_G_AXIS_Y',86.36,137.16),('JOY_G_AXIS_R',86.36,147.32),('JOY_D_AXIS_X',111.76,123.19),('JOY_D_AXIS_Y',111.76,135.89),('JOY_D_AXIS_R',111.76,146.05),('THROTTLE',129.54,110.49),('EXT1',138.43,124.46)]
btn=[('JOY_BTN_G',85.09,109.22),('JOY_BTN_D',109.22,107.95),('STAGE',231.14,241.3)]
# 1) rename connector-side labels
for n,x,y in analog+btn:
    pat=re.compile(r'\((label) "%s"(\n\t\t\(at %s %s )'%(re.escape(n),re.escape(('%g'%x)),re.escape(('%g'%y))))
    m=pat.search(s)
    if not m:
        pat=re.compile(r'\((label) "%s"(\n\t\t\(at %s %s )'%(re.escape(n),re.escape(str(x)),re.escape(str(y)))); m=pat.search(s)
    assert m, n
    s=s[:m.start()]+'(label "%s_IN"'%n+m.group(2)+s[m.end():]
# 2) templates
def block_of(ref):
    i=s.find(f'(property "Reference" "{ref}"'); st=s.rfind('\n\t(symbol\n',0,i)+1; en=s.find('\n\t)\n',i)+4; return s[st:en]
tplR=block_of('R59')            # Device:R in this sheet
tplC=block_of('C40')            # Device:C in this sheet
gnd=None
for m in re.finditer(r'\n\t\(symbol\n\t\t\(lib_id "power:GND"\)',s):
    st=m.start()+1; en=s.find('\n\t)\n',st)+4; gnd=s[st:en]; break
assert gnd
used=set(re.findall(r'"#PWR(\d+)"',open('control_module.kicad_sch').read()+open('Eeloo_Pad.kicad_sch').read()+open('uC1.kicad_sch').read()+open('seg_4x14_module.kicad_sch').read()+open('navball_module.kicad_sch').read()))
pwr=[max(int(u) for u in used)+1]
def setfield(b,name,val):
    if f'(property "{name}" ' in b: return re.sub(r'\(property "%s" "[^"]*"'%re.escape(name),'(property "%s" "%s"'%(name,val),b,1)
    # add hidden property before first (pin
    i=b.find('\n\t\t(pin ')
    prop=f'\n\t\t(property "{name}" "{val}"\n\t\t\t(at 0 0 0)\n\t\t\t(hide yes)\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)'
    return b[:i]+prop+b[i:]
def place(tpl,ref,val,x,y,rot,fields):
    b=tpl
    b=re.sub(r'\(at [-\d.]+ [-\d.]+ \d+\)\n\t\t\(unit','(at %g %g %d)\n\t\t(unit'%(x,y,rot),b,1)
    # move all property positions near the symbol
    b=re.sub(r'(\(property "Reference" "[^"]*"\n\t\t\t)\(at [-\d.]+ [-\d.]+ \d+\)',lambda m:m.group(1)+'(at %g %g %d)'%(x,y-2.0 if rot==90 else y-1.27,0),b,1)
    b=re.sub(r'(\(property "Value" "[^"]*"\n\t\t\t)\(at [-\d.]+ [-\d.]+ \d+\)',lambda m:m.group(1)+'(at %g %g %d)'%(x,y+2.0 if rot==90 else y+1.27,0),b,1)
    b=re.sub(r'(\(property "(?!Reference|Value)[^"]*" "[^"]*"\n\t\t\t)\(at [-\d.]+ [-\d.]+ \d+\)',lambda m:m.group(1)+'(at %g %g 0)'%(x,y),b)
    b=re.sub(r'\(property "Reference" "[^"]*"','(property "Reference" "%s"'%ref,b,1)
    b=re.sub(r'\(reference "[^"]*"\)','(reference "%s")'%ref,b)
    b=re.sub(r'\(property "Value" "[^"]*"','(property "Value" "%s"'%val,b,1)
    for k,v in fields.items(): b=setfield(b,k,v)
    b=re.sub(r'\(uuid "[0-9a-f-]+"\)',lambda m:'(uuid "%s")'%U(),b)
    b=b.replace('(dnp yes)','(dnp no)')
    return b
def label(name,x,y,ang):
    j='left bottom' if ang==0 else 'right bottom'
    return f'\t(label "{name}"\n\t\t(at {x:g} {y:g} {ang})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {j})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n'
def gndsym(x,y):
    n=pwr[0]; pwr[0]+=1
    t=re.sub(r'\(at [-\d.]+ [-\d.]+ (\d+)\)',lambda m:'(at %g %g %s)'%(x,y,m.group(1)),gnd)
    t=re.sub(r'\(reference "[^"]+"\)','(reference "#PWR%03d")'%n,t); t=re.sub(r'\(property "Reference" "[^"]+"','(property "Reference" "#PWR%03d"'%n,t)
    return re.sub(r'\(uuid "[0-9a-f-]+"\)',lambda m:'(uuid "%s")'%U(),t)
R_FP='Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder'; C_FP='Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder'
rn=[135]; cn=[123]
out=''; cells=[]
cols=[248.92,276.86,304.8]; rows=[50.8,64.77,78.74,92.71]
k=0; created=[]
for n,_,_ in analog+btn:
    xc=cols[k%3]; y=rows[k//3]; k+=1
    r=f'R{rn[0]}'; rn[0]+=1
    if n in [a[0] for a in analog]:
        out+=place(tplR,r,'100',xc,y,90,{'Footprint':R_FP,'LCSC Part':'C22775','Description':f'{n} series (ESD / RC filter)'})
        out+=label(f'{n}_IN',xc-3.81,y,180)+label(n,xc+3.81,y,0)
        cx=xc+10.16; c=f'C{cn[0]}'; cn[0]+=1
        out+=place(tplC,c,'10nF',cx,y+5.08,0,{'Footprint':C_FP,'LCSC Part':'C57112','Description':f'{n} RC filter'})
        out+=label(n,cx,y+1.27,0)+gndsym(cx,y+8.89)
        px=xc+16.51; p=f'R{rn[0]}'; rn[0]+=1
        out+=place(tplR,p,'1M',px,y+5.08,0,{'Footprint':R_FP,'LCSC Part':'C22935','Description':f'{n} pull-down (unplugged input reads 0)'})
        out+=label(n,px,y+1.27,0)+gndsym(px,y+8.89)
        created.append((n,r,c,p))
    else:
        out+=place(tplR,r,'1k',xc,y,90,{'Footprint':R_FP,'LCSC Part':'C21190','Description':f'{n} series (ESD)'})
        out+=label(f'{n}_IN',xc-3.81,y,180)+label(n,xc+3.81,y,0)
        created.append((n,r))
anchor=s.rfind('\n\t(sheet_instances')
if anchor<0: anchor=s.rfind('\n\t(embedded_fonts')
s=s[:anchor]+'\n'+out+s[anchor:]
open('new/control_module.kicad_sch','w').write(s)
print(created)
