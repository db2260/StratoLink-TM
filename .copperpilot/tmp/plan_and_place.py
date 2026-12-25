import math
import json
import pcbnew

PCB_PATH = ".copperpilot/tmp/staging/pcb-layout/candidate/StratoLink-TM.kicad_pcb"

BOARD_X1, BOARD_Y1 = 30.0, 20.0
BOARD_X2, BOARD_Y2 = 101.0, 91.0
EDGE_MARGIN = 1.0  # keep courtyards >= 1.0 mm inside Edge.Cuts
MIN_GAP = 0.35     # minimum courtyard-to-courtyard clearance

board = pcbnew.LoadBoard(PCB_PATH)


def get_local_courtyard(fp):
    """Return (x1, y1, x2, y2) relative to fp position at its CURRENT rotation."""
    pos = fp.GetPosition()
    xs, ys = [], []
    for item in fp.GraphicalItems():
        lname = item.GetLayerName()
        if lname in ("F.CrtYd", "B.CrtYd"):
            bb = item.GetBoundingBox()
            xs.extend([(bb.GetLeft() - pos.x) / 1e6, (bb.GetRight() - pos.x) / 1e6])
            ys.extend([(bb.GetTop() - pos.y) / 1e6, (bb.GetBottom() - pos.y) / 1e6])
    if not xs:
        bb = fp.GetBoundingBox(False, False)
        xs = [(bb.GetLeft() - pos.x) / 1e6, (bb.GetRight() - pos.x) / 1e6]
        ys = [(bb.GetTop() - pos.y) / 1e6, (bb.GetBottom() - pos.y) / 1e6]
    return (min(xs), min(ys), max(xs), max(ys))


def set_fp_pose(fp, x_mm, y_mm, rot_deg=0.0):
    fp.SetOrientationDegrees(rot_deg)
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm)))


# First normalize all rotations to 0 to get canonical local courtyards
fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
for fp in fps.values():
    fp.SetOrientationDegrees(0.0)
local_cy = {ref: get_local_courtyard(fp) for ref, fp in fps.items()}


def cy_box(ref, x, y, rot=0.0):
    x1, y1, x2, y2 = local_cy[ref]
    corners = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    rad = math.radians(-rot)  # KiCad CCW rotation
    c, s = math.cos(rad), math.sin(rad)
    rxs = [x + px * c - py * s for px, py in corners]
    rys = [y + px * s + py * c for px, py in corners]
    return (min(rxs), min(rys), max(rxs), max(rys))


def inside_board(box, margin=EDGE_MARGIN):
    x1, y1, x2, y2 = box
    return (
        x1 >= BOARD_X1 + margin
        and y1 >= BOARD_Y1 + margin
        and x2 <= BOARD_X2 - margin
        and y2 <= BOARD_Y2 - margin
    )


def boxes_overlap(a, b, gap=MIN_GAP):
    return not (
        a[2] + gap <= b[0]
        or b[2] + gap <= a[0]
        or a[3] + gap <= b[1]
        or b[3] + gap <= a[1]
    )


# Initial functional anchors (exact center positions for key parts)
placed = {}  # ref -> (x, y, rot, box)


def try_place(ref, x, y, rot=0.0, allow_edge_margin=EDGE_MARGIN):
    box = cy_box(ref, x, y, rot)
    if not inside_board(box, margin=allow_edge_margin):
        return False
    for oref, (_, _, _, obox) in placed.items():
        if boxes_overlap(box, obox):
            return False
    placed[ref] = (x, y, rot, box)
    return True


def place_nearest(ref, tx, ty, rot=0.0, max_r=35.0, step=0.5, margin=EDGE_MARGIN):
    if try_place(ref, tx, ty, rot, allow_edge_margin=margin):
        return True
    # Spiral search outward around target anchor (tx, ty)
    r = step
    while r <= max_r:
        best = None
        best_d = 1e9
        n = max(12, int(2 * math.pi * r / step))
        for i in range(n):
            ang = 2 * math.pi * i / n
            x = round((tx + r * math.cos(ang)) * 2) / 2
            y = round((ty + r * math.sin(ang)) * 2) / 2
            box = cy_box(ref, x, y, rot)
            if not inside_board(box, margin=margin):
                continue
            if any(boxes_overlap(box, obox) for _, (_, _, _, obox) in placed.items()):
                continue
            d = (x - tx) ** 2 + (y - ty) ** 2
            if d < best_d:
                best_d = d
                best = (x, y, rot, box)
        if best is not None:
            placed[ref] = best
            return True
        r += step
    return False


# 1. Fixed large / edge-oriented parts first
# U5 ESP32-S3-WROOM-1: top-left, antenna keepout facing top edge y=20
assert try_place("U5", 55.0, 48.75, 0.0, allow_edge_margin=0.8), f"U5 failed: {cy_box('U5', 55.0, 48.75, 0.0)}"

# J1 USB-C receptacle: top-right edge, facing top edge (rot=0) or right edge (rot=270)
# Place facing right edge (rot=270) on right side around y=30
if not place_nearest("J1", 94.5, 29.0, 270.0, margin=0.8):
    assert place_nearest("J1", 89.0, 26.5, 0.0, margin=0.8), "J1 failed"

# J5 microSD socket: bottom-center edge, facing bottom
assert place_nearest("J5", 68.5, 82.0, 0.0, margin=0.8), "J5 failed"

# U10 RFM95W LoRa module: bottom-left below U5
assert place_nearest("U10", 40.5, 72.0, 0.0, margin=0.8), "U10 failed"

# J6 U.FL antenna connector right beside U10 bottom-left
assert place_nearest("J6", 34.0, 84.0, 0.0, margin=0.8), "J6 failed"

# BZ1 Buzzer: bottom-right area
assert place_nearest("BZ1", 93.0, 82.5, 0.0, margin=0.8), "BZ1 failed"

# J4 GPS 4-pin header: right edge mid-lower
assert place_nearest("J4", 90.0, 56.0, 0.0, margin=0.8), "J4 failed"

# J2 Battery JST PH 2-pin: right edge
assert place_nearest("J2", 89.0, 43.0, 0.0, margin=0.8), "J2 failed"

# SW2 RESET & SW3 BOOT buttons: right of U5
assert place_nearest("SW2", 85.0, 26.0, 0.0, margin=0.8), "SW2 failed"
assert place_nearest("SW3", 85.0, 33.0, 0.0, margin=0.8), "SW3 failed"

# U9 SPI Flash: right below U5, next to U10 (shared SPI bus)
assert place_nearest("U9", 56.0, 66.5, 0.0, margin=0.8), "U9 failed"

# 2. Power converters & big passives
# 3.3V Buck-boost U3 + L1 + C3/C4/C5/C6
anchors = [
    # 3.3V buck-boost cluster (below U5)
    ("U3", 55.0, 74.0, 0.0),
    ("L1", 55.0, 80.0, 0.0),
    ("C3", 50.0, 74.0, 0.0),
    ("C4", 50.0, 77.0, 0.0),
    ("C5", 50.0, 80.0, 0.0),
    ("C6", 50.0, 83.0, 0.0),

    # 5V boost cluster (near bottom-right / J3 / BZ1)
    ("C10", 81.5, 86.0, 0.0),
    ("L2", 82.0, 78.0, 0.0),
    ("U4", 82.0, 73.0, 0.0),
    ("C7", 86.0, 73.0, 0.0),
    ("C8", 86.0, 76.0, 0.0),
    ("C9", 86.0, 79.0, 0.0),
    ("R6", 81.0, 70.0, 0.0),
    ("R7", 85.0, 70.0, 0.0),
    ("J3", 78.0, 82.5, 0.0),

    # USB + ESD + Charger + Power switch + Battery sense (right side)
    ("U1", 92.0, 36.0, 0.0),
    ("R1", 88.0, 36.0, 0.0),
    ("R2", 88.0, 38.5, 0.0),
    ("U2", 95.5, 42.0, 0.0),
    ("C1", 95.5, 39.0, 0.0),
    ("C2", 95.5, 45.5, 0.0),
    ("R3", 95.5, 48.0, 0.0),
    ("R4", 95.5, 50.5, 0.0),
    ("D1", 95.5, 53.0, 0.0),
    ("F1", 84.5, 48.5, 0.0),
    ("Q1", 89.0, 49.0, 0.0),
    ("Q2", 93.0, 49.0, 0.0),
    ("R5", 89.0, 52.0, 0.0),
    ("SW1", 83.5, 54.0, 0.0),
    ("R8", 83.0, 60.0, 0.0),
    ("R9", 83.0, 62.5, 0.0),
    ("C11", 83.0, 65.0, 0.0),

    # MCU decoupling + EN/BOOT + status LED
    ("C12", 82.0, 40.0, 0.0),
    ("C13", 82.0, 42.5, 0.0),
    ("C14", 82.0, 45.0, 0.0),
    ("R11", 82.0, 37.5, 0.0),
    ("D3", 82.0, 22.5, 0.0),
    ("R12", 82.0, 25.0, 0.0),

    # I2C Sensors (BMP390, TMP117, LSM6DSO32) + pullups + decoupling
    ("U6", 90.0, 62.0, 0.0),
    ("U7", 94.0, 62.0, 0.0),
    ("U8", 92.0, 67.0, 0.0),
    ("R15", 87.0, 61.0, 0.0),
    ("R16", 87.0, 63.5, 0.0),
    ("C17", 90.0, 59.5, 0.0),
    ("C18", 94.0, 59.5, 0.0),
    ("C19", 97.5, 62.0, 0.0),
    ("C20", 96.5, 66.0, 0.0),
    ("C21", 96.5, 68.5, 0.0),

    # microSD passives
    ("C15", 62.0, 74.0, 0.0),
    ("C16", 62.0, 71.0, 0.0),
    ("R13", 66.0, 73.0, 0.0),
    ("R14", 70.0, 73.0, 0.0),

    # LoRa + Flash passives
    ("C24", 41.0, 83.0, 0.0),
    ("C23", 45.0, 83.0, 0.0),
    ("R18", 41.0, 86.0, 0.0),
    ("C22", 61.5, 66.0, 0.0),
    ("R17", 61.5, 68.5, 0.0),

    # Buzzer driver
    ("D2", 89.0, 73.0, 0.0),
    ("Q3", 94.0, 73.0, 0.0),
    ("R10", 90.0, 76.0, 0.0),
]

failed = []
for ref, tx, ty, rot in anchors:
    if ref not in fps:
        failed.append((ref, "missing"))
        continue
    if not place_nearest(ref, tx, ty, rot, max_r=45.0, step=0.5, margin=0.8):
        failed.append((ref, "no_space"))

# Check any unplaced footprints
for ref in sorted(fps):
    if ref not in placed:
        if not place_nearest(ref, 65.0, 75.0, 0.0, max_r=50.0, step=0.5, margin=0.8):
            failed.append((ref, "unplaced"))

print(f"Placed: {len(placed)}/{len(fps)}, Failed: {failed}")

# Verify zero overlaps and all inside board
overlaps = []
out_of_bounds = []
refs = sorted(placed)
for i, r1 in enumerate(refs):
    b1 = placed[r1][3]
    if not inside_board(b1, margin=0.5):
        out_of_bounds.append((r1, [round(v, 2) for v in b1]))
    for r2 in refs[i + 1 :]:
        b2 = placed[r2][3]
        if boxes_overlap(b1, b2, gap=0.0):
            overlaps.append((r1, r2))

print(f"Overlaps: {len(overlaps)} {overlaps}")
print(f"Out of bounds: {len(out_of_bounds)} {out_of_bounds}")

if not failed and not overlaps and not out_of_bounds:
    for ref, (x, y, rot, _) in placed.items():
        set_fp_pose(fps[ref], x, y, rot)
    pcbnew.SaveBoard(PCB_PATH, board)
    print("SAVED placement to", PCB_PATH)
    with open(".copperpilot/tmp/placement_summary.json", "w") as f:
        json.dump({r: {"x": v[0], "y": v[1], "rot": v[2]} for r, v in placed.items()}, f, indent=2)
