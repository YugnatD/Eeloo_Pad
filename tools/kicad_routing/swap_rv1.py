import sys; SRC,OUT=sys.argv[1],sys.argv[2]
exec(open('padd_lib_sl.py').read())
old=b.FindFootprintByReference('RV1'); pos=old.GetPosition(); rot=old.GetOrientationDegrees()
nets={}
for p in old.Pads(): nets[p.GetNumber()]=p.GetNet()
b.Remove(old)
fp=new_fp('RV','RV1','R59'); fp.SetPosition(pos); fp.SetOrientationDegrees(rot)
for p in fp.Pads(): p.SetNet(nets[p.GetNumber()])
print('RV1 swapped',M(pos.x),M(pos.y),rot)
b.Save(OUT)
