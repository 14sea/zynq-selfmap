# zynq-selfmap probe design s5b — cell -> {site, LUT position}, by LUT number, and what each input of each LUT hangs on, for build_s5b.tcl.
# Written by make_s5b.py.
set placed {
    {regs/luts/lut0} {SLICE_X11Y7 A6LUT}  {regs/luts/lut1} {SLICE_X11Y7 B6LUT}  {regs/luts/lut2} {SLICE_X11Y7 C6LUT}  {regs/luts/lut3} {SLICE_X11Y7 D6LUT}
    {regs/luts/lut4} {SLICE_X11Y9 A6LUT}  {regs/luts/lut5} {SLICE_X11Y9 B6LUT}  {regs/luts/lut6} {SLICE_X11Y9 C6LUT}  {regs/luts/lut7} {SLICE_X11Y9 D6LUT}
    {regs/luts/lut8} {SLICE_X18Y92 A6LUT}  {regs/luts/lut9} {SLICE_X18Y92 B6LUT}  {regs/luts/lut10} {SLICE_X18Y92 C6LUT}  {regs/luts/lut11} {SLICE_X18Y92 D6LUT}
    {regs/luts/lut12} {SLICE_X18Y94 A6LUT}  {regs/luts/lut13} {SLICE_X18Y94 B6LUT}  {regs/luts/lut14} {SLICE_X18Y94 C6LUT}  {regs/luts/lut15} {SLICE_X18Y94 D6LUT}
    {regs/luts/lut16} {SLICE_X25Y77 A6LUT}  {regs/luts/lut17} {SLICE_X25Y77 B6LUT}  {regs/luts/lut18} {SLICE_X25Y77 C6LUT}  {regs/luts/lut19} {SLICE_X25Y77 D6LUT}
    {regs/luts/lut20} {SLICE_X25Y79 A6LUT}  {regs/luts/lut21} {SLICE_X25Y79 B6LUT}  {regs/luts/lut22} {SLICE_X25Y79 C6LUT}  {regs/luts/lut23} {SLICE_X25Y79 D6LUT}
    {regs/luts/lut24} {SLICE_X33Y62 A6LUT}  {regs/luts/lut25} {SLICE_X33Y62 B6LUT}  {regs/luts/lut26} {SLICE_X33Y62 C6LUT}  {regs/luts/lut27} {SLICE_X33Y62 D6LUT}
    {regs/luts/lut28} {SLICE_X33Y64 A6LUT}  {regs/luts/lut29} {SLICE_X33Y64 B6LUT}  {regs/luts/lut30} {SLICE_X33Y64 C6LUT}  {regs/luts/lut31} {SLICE_X33Y64 D6LUT}
    {regs/luts/lut32} {SLICE_X40Y47 A6LUT}  {regs/luts/lut33} {SLICE_X40Y47 B6LUT}  {regs/luts/lut34} {SLICE_X40Y47 C6LUT}  {regs/luts/lut35} {SLICE_X40Y47 D6LUT}
    {regs/luts/lut36} {SLICE_X40Y49 A6LUT}  {regs/luts/lut37} {SLICE_X40Y49 B6LUT}  {regs/luts/lut38} {SLICE_X40Y49 C6LUT}  {regs/luts/lut39} {SLICE_X40Y49 D6LUT}
    {regs/luts/lut40} {SLICE_X14Y32 A6LUT}  {regs/luts/lut41} {SLICE_X14Y32 B6LUT}  {regs/luts/lut42} {SLICE_X14Y32 C6LUT}  {regs/luts/lut43} {SLICE_X14Y32 D6LUT}
    {regs/luts/lut44} {SLICE_X14Y34 A6LUT}  {regs/luts/lut45} {SLICE_X14Y34 B6LUT}  {regs/luts/lut46} {SLICE_X14Y34 C6LUT}  {regs/luts/lut47} {SLICE_X14Y34 D6LUT}
    {regs/luts/lut48} {SLICE_X21Y17 A6LUT}  {regs/luts/lut49} {SLICE_X21Y17 B6LUT}  {regs/luts/lut50} {SLICE_X21Y17 C6LUT}  {regs/luts/lut51} {SLICE_X21Y17 D6LUT}
    {regs/luts/lut52} {SLICE_X21Y19 A6LUT}  {regs/luts/lut53} {SLICE_X21Y19 B6LUT}  {regs/luts/lut54} {SLICE_X21Y19 C6LUT}  {regs/luts/lut55} {SLICE_X21Y19 D6LUT}
    {regs/luts/lut56} {SLICE_X27Y2 A6LUT}  {regs/luts/lut57} {SLICE_X27Y2 B6LUT}  {regs/luts/lut58} {SLICE_X27Y2 C6LUT}  {regs/luts/lut59} {SLICE_X27Y2 D6LUT}
    {regs/luts/lut60} {SLICE_X27Y4 A6LUT}  {regs/luts/lut61} {SLICE_X27Y4 B6LUT}  {regs/luts/lut62} {SLICE_X27Y4 C6LUT}  {regs/luts/lut63} {SLICE_X27Y4 D6LUT}
}
set pins {I0 A1 I1 A2 I2 A3 I3 A4 I4 A5 I5 A6}
# for each LUT its six inputs, I0 first: r<i> a bit of the address register, l<x> the LUT of that number
set hangs {
    r0 r1 r2 r3 r4 r5
    r0 r1 r2 r3 r4 r5
    l3 r1 l13 l11 r4 l54
    l11 r1 r2 l35 r4 r5
    r0 r1 r2 r3 r4 r5
    l59 l31 r2 l39 l38 l50
    r0 r1 r2 r3 r4 r5
    r0 r1 l25 r3 l40 l56
    l11 r1 r2 r3 l35 r5
    r0 r1 r2 r3 r4 r5
    r3 r4 r5 r0 r1 r2
    l35 r1 r2 r3 l10 r5
    r0 l3 r2 r3 l11 r5
    r0 r1 r2 r3 l37 r5
    r4 r5 r0 l11 r2 r3
    r0 r1 r2 r3 r4 r5
    r0 r1 r2 r3 r4 r5
    l11 r1 r2 r3 r4 r5
    r0 r1 l35 r3 r4 r5
    r0 r1 r2 r3 r4 r5
    r0 r1 r2 r3 r4 l46
    r2 l11 r4 l8 l30 l53
    r0 r1 r2 r3 r4 r5
    r0 r1 r2 l11 l24 r5
    r0 r1 l35 r3 r4 r5
    r0 r1 r2 r3 r4 r5
    r2 r3 r4 l51 r0 r1
    r0 r1 r2 r3 r4 r5
    r0 r1 r2 r3 r4 r5
    l11 r1 l3 r3 r4 l52
    l11 r1 r2 l24 l23 r5
    r0 r1 l28 r3 r4 r5
    l46 r1 r2 l63 r4 l63
    r5 l37 r1 r2 r3 r4
    r0 r1 r2 r3 r4 r5
    r0 r1 r2 r3 r4 r5
    r0 l52 r2 l46 r4 l3
    r0 r1 r2 l34 r4 r5
    r0 r1 r2 r3 r4 l52
    l11 r1 r2 l22 l3 l35
    r0 r1 r2 r3 r4 r5
    r0 r1 r2 r3 r4 r5
    r0 r1 r2 r3 r4 r5
    r2 l27 l35 l26 r0 l11
    r0 r1 r2 r3 r4 l15
    r0 r1 l21 r3 r4 l5
    r0 r1 r2 r3 r4 r5
    l13 l3 l20 l1 l2 l11
    r1 l52 r3 r4 l42 l49
    r0 l35 r2 r3 r4 l38
    l6 r1 r2 r3 r4 l8
    l38 l33 r2 r3 l33 r5
    r4 r5 r0 r1 r2 r3
    l11 r1 l3 r3 r4 r5
    r0 r1 r2 r3 r4 l7
    r0 r1 r2 r3 r4 r5
    l16 r1 r2 r3 r4 r5
    r0 l60 r2 r3 r4 r5
    l0 r1 r2 r3 l62 r5
    r0 l3 l38 r3 l11 r5
    r0 r1 r2 r3 r4 r5
    l44 r1 r2 l15 r4 r5
    l46 r1 r2 r3 r4 r5
    l18 l11 r2 l18 r4 r5
}
