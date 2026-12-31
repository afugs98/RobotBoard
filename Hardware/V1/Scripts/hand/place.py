"""place.py BOARD REF=x,y,rot ...: move footprints (board mm, degrees)."""
import sys
import pcbnew as p
b = p.LoadBoard(sys.argv[1])
for a in sys.argv[2:]:
    ref, v = a.split("=")
    x, y, r = map(float, v.split(","))
    f = b.FindFootprintByReference(ref)
    o = (p.ToMM(f.GetPosition().x) - 50, p.ToMM(f.GetPosition().y) - 50, f.GetOrientationDegrees())
    f.SetPosition(p.VECTOR2I(p.FromMM(x + 50), p.FromMM(y + 50)))
    f.SetOrientationDegrees(r)
    print("%s (%.2f, %.2f) %.0f -> (%.2f, %.2f) %.0f" % ((ref,) + o + (x, y, r)))
b.Save(sys.argv[1])
