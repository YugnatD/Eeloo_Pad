import re
def setf(s,ref,fields):
    i=s.find(f'(property "Reference" "{ref}"'); assert i>0, ref
    st=s.rfind('\n\t(symbol\n',0,i); en=s.find('\n\t)\n',i); b=s[st:en]
    for k,v in fields.items():
        if f'(property "{k}" ' in b: b=re.sub(r'\(property "%s" "[^"]*"'%re.escape(k),'(property "%s" "%s"'%(k,v),b,1)
        else:
            j=b.find('\n\t\t(pin ')
            m=re.search(r'\(at ([-\d.]+) ([-\d.]+) \d+\)',b)
            b=b[:j]+f'\n\t\t(property "{k}" "{v}"\n\t\t\t(at {m.group(1)} {m.group(2)} 0)\n\t\t\t(hide yes)\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)'+b[j:]
    return s[:st]+b+s[en:]
cm=open('orig_cm.kicad_sch').read()
UR='UNI-ROYAL(Uniroyal Elec)'
for n in range(135,150,2): cm=setf(cm,f'R{n}',{'Manufacturer_Part_Number':'0603WAF1000T5E','Manufacturer_Name':UR,'LCSC Part':'C22775'})
for n in range(136,151,2): cm=setf(cm,f'R{n}',{'Manufacturer_Part_Number':'0603WAF1004T5E','Manufacturer_Name':UR,'LCSC Part':'C22935'})
for n in (151,152,153): cm=setf(cm,f'R{n}',{'Manufacturer_Part_Number':'0603WAF1001T5E','Manufacturer_Name':UR,'LCSC Part':'C21190'})
for n in range(123,131): cm=setf(cm,f'C{n}',{'Manufacturer_Part_Number':'0603B103K500NT','Manufacturer_Name':'FH (Guangdong Fenghua Advanced Tech)','LCSC Part':'C57112'})
cm=setf(cm,'J46',{'LCSC Part':'C160262','Manufacturer_Part_Number':'B2B-EH-A(LF)(SN)','Manufacturer_Name':'JST'})
open('control_module.kicad_sch','w').write(cm)
rt=open('orig_root.kicad_sch').read()
rt=setf(rt,'J45',{'LCSC Part':'C381116','Manufacturer_Part_Number':'DC-005-5A-2.0','Manufacturer_Name':'XKB Connection'})
rt=setf(rt,'D10',{'Value':'ESD5Z6.0','LCSC Part':'C82323','Manufacturer_Part_Number':'ESD5Z6.0T1G','Manufacturer_Name':'onsemi'})
open('Eeloo_Pad.kicad_sch','w').write(rt)
print('ok')
