import ctypes
import subprocess
import sys

JAVA = r"C:\Users\test1\AppData\Local\CopperPilot\runtimes\java\25.0.4.1+1\jdk-25.0.4.1+1-jre\bin\java.exe"

def to_short(p):
    if " " not in p or len(p) < 4:
        return p
    buf = ctypes.create_unicode_buffer(1024)
    if ctypes.windll.kernel32.GetShortPathNameW(p, buf, 1024):
        return buf.value
    # If the output .ses file does not exist yet, shorten its parent dir
    import os
    parent, base = os.path.split(p)
    if parent and ctypes.windll.kernel32.GetShortPathNameW(parent, buf, 1024):
        return os.path.join(buf.value, base)
    return p

args = [JAVA]
for a in sys.argv[1:]:
    if "Boltzmann labs" in a:
        args.append(to_short(a))
    else:
        args.append(a)

sys.exit(subprocess.call(args))
