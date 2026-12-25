import uuid

p = '.copperpilot/tmp/staging/fix-review-01/candidate/StratoLink-TM.kicad_sch'
txt = open(p, 'r', encoding='utf-8').read()

# 1. Clean up full-path lib_id on J1 to canonical Connector:USB_C_Receptacle_USB2.0_16P
bad_lib = r'C:\Users\test1\AppData\Local\Programs\KiCad\10.0\share\kicad\symbols\Connector:USB_C_Receptacle_USB2.0_16P'
good_lib = 'Connector:USB_C_Receptacle_USB2.0_16P'
cnt = txt.count(bad_lib)
txt = txt.replace(bad_lib, good_lib)
print(f'Cleaned lib_id occurrences: {cnt}')

# 2. Add global_label "GND" at J1.A1 (17.78, 74.93) and J1.SH (10.16, 74.93) matching the sheet convention
def make_gnd_label(x, y):
    u = str(uuid.uuid4())
    return (
        f'\n\t(global_label "GND"\n'
        f'\t\t(shape passive)\n'
        f'\t\t(at {x} {y} 270)\n'
        f'\t\t(effects (font (size 1.27 1.27)) (justify left))\n'
        f'\t\t(uuid "{u}")\n'
        f'\t\t(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        f'\t)\n'
    )

insert_at = txt.rfind(')')
new_labels = make_gnd_label(17.78, 74.93) + make_gnd_label(10.16, 74.93)
txt = txt[:insert_at] + new_labels + txt[insert_at:]

open(p, 'w', encoding='utf-8').write(txt)
print('Added GND global labels for J1.A1/A12/B1/B12 and J1.SH')
