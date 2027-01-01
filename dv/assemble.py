"""Inject observers in a scratch module, retaining the pinned source."""
from pathlib import Path
import sys


def insert(text, anchor, new):
    if text.count(anchor) != 1:
        raise ValueError(f"Expected one occurrence of {anchor!r}")
    return text.replace(anchor, new + anchor)


part = sys.argv[1]
rtl, end = Path("src/tile.sv").read_text().rsplit("endmodule", 1)
if end.strip():
    raise ValueError("Unexpected trailing source")
if part == "mesh":
    rtl = insert(rtl, " wire [7:0] x[", """
 wire discard = rst || (state==IDLE && !pause && cmd_valid);
 wire step_run = !rst && !pause && state==RUN;
""")
    rtl = insert(rtl, "   for(genvar j=", Path("dv/lanes.svh").read_text())
    # Check the exact port binding before abstracting the separately proven MAC.
    instance = "mac unit(x[i][j],y[i][j],sum,ns);"
    rtl = insert(rtl, instance, Path("dv/cell.svh").read_text())
    rtl = rtl.replace(instance, "assign ns=arbitrary_mac;")
print(rtl)
print(Path("rank.svh").read_text().split("wire [8:0] rank")[0])
if part != "mesh":
    print(Path(f"dv/{part}.svh").read_text())
print("endmodule")
