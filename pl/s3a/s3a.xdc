# zynq-selfmap probe design s3a — constraints. docs/s3_plan.md, sections 6 and 17.
#
# The clock: as s2a's.
create_clock -period 10.000 -name fclk0 [get_pins ps7/FCLKCLK[0]]

# The probes: eight flip-flops on the eight flip-flop positions of one site. The site is the
# next term of the rule that chose s2b's ten single sites (pl/s3a/design.json says it in full).
# The position is given before the site, as s2a.xdc found it must be. The names of the positions
# are Vivado's; the build script asks Vivado which the site has and fails unless these are they.
set_property BEL AFF          [get_cells regs/probe0]
set_property LOC SLICE_X10Y77 [get_cells regs/probe0]
set_property BEL BFF          [get_cells regs/probe1]
set_property LOC SLICE_X10Y77 [get_cells regs/probe1]
set_property BEL CFF          [get_cells regs/probe2]
set_property LOC SLICE_X10Y77 [get_cells regs/probe2]
set_property BEL DFF          [get_cells regs/probe3]
set_property LOC SLICE_X10Y77 [get_cells regs/probe3]
set_property BEL A5FF         [get_cells regs/probe4]
set_property LOC SLICE_X10Y77 [get_cells regs/probe4]
set_property BEL B5FF         [get_cells regs/probe5]
set_property LOC SLICE_X10Y77 [get_cells regs/probe5]
set_property BEL C5FF         [get_cells regs/probe6]
set_property LOC SLICE_X10Y77 [get_cells regs/probe6]
set_property BEL D5FF         [get_cells regs/probe7]
set_property LOC SLICE_X10Y77 [get_cells regs/probe7]
