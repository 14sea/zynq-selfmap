# Build the probe design bram_b: synthesis, placement, routing, the bitstream, and a record.
#
#   vivado -mode batch -source build_bram_b.tcl -tclargs <outdir>
#
# As build_bram_a.tcl, for the second design of the stage BRAM (docs/bram_plan.md, sections 23 and 24). What this script asks
# Vivado beyond building, and it stops with an error unless each holds:
#   1. the design has exactly the block RAMs of placed.tcl — one RAMB18E1 for each site of ramb18_sites.txt — and no
#      other RAM, shift register, block RAM or FIFO, inferred or instantiated;
#   2. each sits on the site the constraints name, and is what the source made it: port A of 18 bits, port B of
#      the width placed.tcl names, no output register;
#   3. every net is routed, and setup and hold timing are met.
# It writes the bitstream and the record, and nothing else that describes the design: no logic location file, no
# mask file, no readback file, no report. The bitstream is an opaque file to everything in this repository; its
# hash says which design was loaded.

set outdir [lindex $argv 0]
set part   xc7z010clg400-1
set here   [file dirname [file normalize [info script]]]
set repo   [file dirname [file dirname $here]]
file mkdir $outdir

# cell -> site -> the width of port B: written by make_bram_b.py, as bram_b.xdc and design.json are (a test holds the three alike)
source $here/placed.tcl

set srcs [list $here/bram_b_top.v $here/bram_b_regs.v $repo/imported/fabricmap/carrier_axi3_lite.v]
create_project -in_memory -part $part
add_files -norecurse $srcs
add_files -fileset constrs_1 -norecurse $here/bram_b.xdc

# no shift register is made of flip-flops, anywhere; the hierarchy is kept so that the cells have their names
synth_design -top bram_b_top -part $part -flatten_hierarchy none -no_srlextract
opt_design

# ---- 1. the memory primitives of the design, whatever made them
proc memory_cells {} {
    set out {}
    foreach c [get_cells -hierarchical -filter {IS_PRIMITIVE && PRIMITIVE_LEVEL != MACRO}] {
        set ref [get_property REF_NAME $c]
        if {[regexp {^(RAM|SRL|FIFO|ROM)} $ref]} { lappend out [list [get_property NAME $c] $ref] }
    }
    return [lsort $out]
}
set mem [memory_cells]
set wanted {}
foreach {cell site wb} $placed { lappend wanted [list $cell RAMB18E1] }
if {$mem ne [lsort $wanted]} {
    error "the memory primitives of the design are not the [llength $wanted] block RAMs that were instantiated: [llength $mem] found, the first [lrange $mem 0 2]"
}

place_design
route_design

# ---- 1 again, after everything that could have changed the netlist
if {[memory_cells] ne $mem} { error "the memory primitives changed during implementation: [memory_cells]" }

# ---- 2. where they are, and what they are
set where_json {}
set wrong {}
foreach {cell site wb} $placed {
    set c [get_cells -hierarchical -filter [format {NAME == "%s"} $cell]]
    if {[llength $c] != 1} { error "$cell: [llength $c] cells of that name" }
    set loc [get_property LOC $c]
    if {$loc ne $site} { lappend wrong "$cell is on $loc, not on $site" }
    if {[info exists taken($loc)]} { lappend wrong "$cell is on $loc, where $taken($loc) is" }
    set taken($loc) $cell
    foreach {prop value} [list RAM_MODE TDP READ_WIDTH_A 18 WRITE_WIDTH_A 18 READ_WIDTH_B $wb WRITE_WIDTH_B $wb DOA_REG 0 DOB_REG 0 WRITE_MODE_A NO_CHANGE WRITE_MODE_B NO_CHANGE] {
        if {[get_property $prop $c] ne $value} { lappend wrong "$cell has $prop [get_property $prop $c], not $value" }
    }
    lappend where_json "    \"$cell\": {\"site\": \"$loc\", \"primitive\": \"[get_property REF_NAME $c]\", \"width_b\": [get_property READ_WIDTH_B $c]}"
}
if {[llength $wrong] != 0} { error "not as the source and the constraints have them: [join [lrange $wrong 0 5] {; }]" }

# ---- 3. routed, and in time
set unrouted [get_nets -hierarchical -quiet -filter {ROUTE_STATUS == UNROUTED || ROUTE_STATUS == PARTIAL || ROUTE_STATUS == CONFLICTS || ROUTE_STATUS == ANTENNAS}]
if {[llength $unrouted] != 0} { error "[llength $unrouted] net(s) not routed: [lrange $unrouted 0 4]" }
set setup [get_timing_paths -max_paths 1 -nworst 1 -setup]
set hold  [get_timing_paths -max_paths 1 -nworst 1 -hold]
if {[llength $setup] != 1 || [llength $hold] != 1} { error "no timing path found: the clock constraint did not take" }
set wns [get_property SLACK $setup]
set whs [get_property SLACK $hold]
if {$wns < 0 || $whs < 0} { error "timing is not met: setup slack $wns ns, hold slack $whs ns" }

write_bitstream -force $outdir/bram_b.bit

# ---- the record
set src_json {}
foreach f [concat $srcs [list $here/bram_b.xdc $here/placed.tcl $here/ramb18_sites.txt $here/build_bram_b.tcl]] {
    set rel [string range $f [expr {[string length $repo] + 1}] end]
    lappend src_json "    \"$rel\": \"[lindex [exec sha256sum $f] 0]\""
}
set fh [open $outdir/build.json w]
puts $fh "{"
puts $fh " \"schema\": \"probe_design_build\","
puts $fh " \"schema_version\": 1,"
puts $fh " \"name\": \"bram_b\","
puts $fh " \"part\": \"$part\","
puts $fh " \"vivado\": \"[version -short]\","
puts $fh " \"memory_primitives\": {"
puts $fh [join $where_json ",\n"]
puts $fh " },"
puts $fh " \"setup_slack_ns\": $wns,"
puts $fh " \"hold_slack_ns\": $whs,"
puts $fh " \"clock_period_ns\": [get_property PERIOD [get_clocks fclk0]],"
puts $fh " \"bitstream\": {\"file\": \"bram_b.bit\", \"sha256\": \"[lindex [exec sha256sum $outdir/bram_b.bit] 0]\", \"bytes\": [file size $outdir/bram_b.bit]},"
puts $fh " \"sources\": {"
puts $fh [join $src_json ",\n"]
puts $fh " }"
puts $fh "}"
close $fh
puts "BRAM_B BUILD OK -> $outdir/bram_b.bit"
