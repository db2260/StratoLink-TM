import math
import pcbnew

PCB_PATH = ".copperpilot/tmp/staging/pcb-layout/candidate/StratoLink-TM.kicad_pcb"
b = pcbnew.LoadBoard(PCB_PATH)

# Targets: 4 GND pads/islands from DRC
targets = [
    ("C22_GND", 63.775, 66.0),
    ("C16_GND", 64.975, 70.5),
    ("U9_GND", 52.4125, 68.405),
    ("J5_GND", 70.895, 76.55),
]

def dist_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

obstacles = []  # (layer, x1, y1, x2, y2, r, net)
for t in b.GetTracks():
    net = t.GetNetname()
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        obstacles.append(("BOTH", p.x/1e6, p.y/1e6, p.x/1e6, p.y/1e6, t.GetWidth()/2e6, net))
    else:
        s, e = t.GetStart(), t.GetEnd()
        obstacles.append((t.GetLayerName(), s.x/1e6, s.y/1e6, e.x/1e6, e.y/1e6, t.GetWidth()/2e6, net))

for fp in b.GetFootprints():
    for pad in fp.Pads():
        net = pad.GetNetname()
        p = pad.GetPosition()
        sz = pad.GetSize()
        r = max(sz.x, sz.y) / 2e6
        l = "BOTH" if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else "F.Cu"
        obstacles.append((l, p.x/1e6, p.y/1e6, p.x/1e6, p.y/1e6, r, net))

def is_clear(x, y, via_r=0.25, clr=0.16):
    for l, x1, y1, x2, y2, r, net in obstacles:
        if net == "GND":
            continue
        if dist_seg(x, y, x1, y1, x2, y2) < via_r + r + clr:
            return False
    return True

for name, tx, ty in targets:
    best = None
    best_d = 1e9
    for dx in [i * 0.2 for i in range(-12, 13)]:
        for dy in [j * 0.2 for j in range(-12, 13)]:
            x, y = round(tx + dx, 3), round(ty + dy, 3)
            if is_clear(x, y):
                d = math.hypot(dx, dy)
                if d < best_d:
                    best_d = d
                    best = (x, y)
    print(f"{name}: target=({tx},{ty}) -> clear_via={best} dist={round(best_d,3)}")
