import re

p = '.copperpilot/tmp/staging/fix-review-01/candidate/StratoLink-TM.kicad_sch'
txt = open(p, 'r', encoding='utf-8').read()

u8_targets = [(381.0, 161.29), (381.0, 163.83)]
j1_y_min, j1_y_max = 49.0, 68.0

out = []
i = 0
n = len(txt)
u8_changed = 0
j1_removed = 0

while i < n:
    idx = txt.find('(global_label ', i)
    if idx == -1:
        out.append(txt[i:])
        break
    out.append(txt[i:idx])
    # Find matching closing paren
    depth = 0
    j = idx
    in_str = False
    while j < n:
        c = txt[j]
        if c == '"' and (j == 0 or txt[j-1] != '\\'):
            in_str = not in_str
        elif not in_str:
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    j += 1
                    break
        j += 1
    block = txt[idx:j]
    am = re.search(r'\(at\s+([\d.-]+)\s+([\d.-]+)', block)
    replaced = False
    if am:
        x, y = float(am.group(1)), float(am.group(2))
        for tx, ty in u8_targets:
            if abs(x - tx) < 0.05 and abs(y - ty) < 0.05 and block.startswith('(global_label "GND"'):
                u8_changed += 1
                print(f'U8: changed GND -> +3V3 at ({x}, {y})')
                out.append(block.replace('"GND"', '"+3V3"', 1))
                replaced = True
                break
        if not replaced and abs(x - 45.72) < 0.05 and j1_y_min <= y <= j1_y_max:
            j1_removed += 1
            name_m = re.search(r'\(global_label\s+"([^"]+)"', block)
            print(f'J1: removed old label {name_m.group(1) if name_m else "?"} at ({x}, {y})')
            replaced = True
    if not replaced:
        out.append(block)
    i = j

open(p, 'w', encoding='utf-8').write(''.join(out))
print(f'Summary: u8_changed={u8_changed}, j1_removed={j1_removed}')
