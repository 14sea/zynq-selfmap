# Build the probe design s3a: synthesis, placement, routing, the bitstream, and a record.
#
#   vivado -mode batch -source build_s3a.tcl -tclargs <outdir>
#
# What this script asks Vivado beyond building (docs/s3_plan.md, sections 6 and 17), and it stops
# with an error unless each holds:
#   1. the design has the eight probes — eight FDRE of the names the constraints place — exactly one
#      CAPTUREE2, and no RAM, shift register, block RAM, FIFO or ROM, inferred or instantiated;
#   2. the site the constraints name has exactly eight flip-flop positions, by Vivado's own list of
#      that site's positions, and each probe sits on the one the constraints give it;
#   3. each probe has the initial value the source gives it;
#   4. every net is routed, and setup and hold timing are met;
#   5. the capture primitive has ONESHOT "FALSE", as Vivado has it after implementation.
# It writes the bitstream and the record, and nothing else that describes the design: no logic
# location file, no mask file, no readback file, no report. The bitstream is an opaque file to
# everything in this repository; its hash says which design was loaded.
#
# One thing is asked of Vivado's model of the part here that the builds of S2 did not ask: the
# names of the positions of one site (point 4 of section 17). Nothing of where they lie.

set outdir [lindex $argv 0]
set part   xc7z010clg400-1
set here   [file dirname [file normalize [info script]]]
set repo   [file dirname [file dirname $here]]
file mkdir $outdir

# cell -> {site, position, initial value}: as in s3a.xdc and in design.json (a test holds the three alike)
set site SLICE_X10Y77
set placed {
    regs/probe0 {AFF  1}   regs/probe1 {BFF  0}   regs/probe2 {CFF  0}   regs/probe3 {DFF  1}
    regs/probe4 {A5FF 0}   regs/probe5 {B5FF 1}   regs/probe6 {C5FF 1}   regs/probe7 {D5FF 0}
}

set srcs [list $here/s3a_top.v $here/s3a_regs.v $repo/imported/fabricmap/carrier_axi3_lite.v]
create_project -in_memory -part $part
add_files -norecurse $srcs
add_files -fileset constrs_1 -norecurse $here/s3a.xdc

# no shift register is made of flip-flops, anywhere; the hierarchy is kept so that the cells have their names
synth_design -top s3a_top -part $part -flatten_hierarchy none -no_srlextract
opt_design

# ---- 1. what the design is made of
proc leaves {} { return [get_cells -hierarchical -filter {IS_PRIMITIVE && PRIMITIVE_LEVEL != MACRO}] }
proc memory_cells {} {
    set out {}
    foreach c [leaves] {
        set ref [get_property REF_NAME $c]
        if {[regexp {^(RAM|SRL|FIFO|ROM)} $ref]} { lappend out [list [get_property NAME $c] $ref] }
    }
    return [lsort $out]
}
proc capture_cells {} {
    set out {}
    foreach c [leaves] { if {[get_property REF_NAME $c] eq "CAPTUREE2"} { lappend out [get_property NAME $c] } }
    return [lsort $out]
}
proc check_made_of {placed} {
    if {[llength [memory_cells]] != 0} { error "the design has memory primitives: [memory_cells]" }
    if {[capture_cells] ne "regs/capture"} { error "the capture primitives of the design are not the one that was instantiated: [capture_cells]" }
    foreach {cell where} $placed {
        set c [get_cells -quiet $cell]
        if {[llength $c] != 1} { error "$cell: [llength $c] cells of that name" }
        if {[get_property REF_NAME $c] ne "FDRE"} { error "$cell is a [get_property REF_NAME $c], not an FDRE" }
    }
}
check_made_of $placed

place_design
route_design

# ---- 1 again, after everything that could have changed the netlist
check_made_of $placed

# ---- 2. the flip-flop positions of the site, and where the eight are
set positions {}
foreach b [get_bels -of_objects [get_sites $site]] {
    set name [lindex [split [get_property NAME $b] /] end]
    if {[regexp {FF$} $name]} { lappend positions $name }
}
set positions [lsort $positions]
set wanted {}
foreach {cell where} $placed { lappend wanted [lindex $where 0] }
if {[llength $positions] != 8 || $positions ne [lsort $wanted]} {
    error "the flip-flop positions of $site are {$positions}; the constraints name {[lsort $wanted]}"
}
set where_json {}
set wrong {}
foreach {cell where} $placed {
    set c [get_cells $cell]
    set loc [get_property LOC $c]
    set bel [lindex [split [get_property BEL $c] .] end]
    set init [get_property INIT $c]
    if {$loc ne $site || $bel ne [lindex $where 0]} { lappend wrong "$cell is on $loc $bel, not on $site [lindex $where 0]" }
    if {[info exists taken($bel)]} { lappend wrong "$cell is on $bel, where $taken($bel) is" }
    set taken($bel) $cell
    # ---- 3. the initial value, as Vivado has it after implementation
    if {$init ne "1'b[lindex $where 1]"} { lappend wrong "$cell has the initial value $init, not 1'b[lindex $where 1]" }
    lappend where_json "    \"$cell\": {\"site\": \"$loc\", \"bel\": \"$bel\", \"primitive\": \"[get_property REF_NAME $c]\", \"init\": [lindex $where 1]}"
}
if {[llength $wrong] != 0} { error "not as the constraints and the source have them: [join $wrong {; }]" }

# ---- 4. routed, and in time
set unrouted [get_nets -hierarchical -quiet -filter {ROUTE_STATUS == UNROUTED || ROUTE_STATUS == PARTIAL || ROUTE_STATUS == CONFLICTS || ROUTE_STATUS == ANTENNAS}]
if {[llength $unrouted] != 0} { error "[llength $unrouted] net(s) not routed: [lrange $unrouted 0 4]" }
set setup [get_timing_paths -max_paths 1 -nworst 1 -setup]
set hold  [get_timing_paths -max_paths 1 -nworst 1 -hold]
if {[llength $setup] != 1 || [llength $hold] != 1} { error "no timing path found: the clock constraint did not take" }
set wns [get_property SLACK $setup]
set whs [get_property SLACK $hold]
if {$wns < 0 || $whs < 0} { error "timing is not met: setup slack $wns ns, hold slack $whs ns" }

# ---- 5. the capture primitive, as Vivado has it after implementation: every capture, not the first only
set oneshot [get_property ONESHOT [get_cells regs/capture]]
if {$oneshot ne "FALSE"} { error "the capture primitive has ONESHOT $oneshot, not FALSE" }

write_bitstream -force $outdir/s3a.bit

# ---- the record
set src_json {}
foreach f [concat $srcs [list $here/s3a.xdc $here/build_s3a.tcl]] {
    set rel [string range $f [expr {[string length $repo] + 1}] end]
    lappend src_json "    \"$rel\": \"[lindex [exec sha256sum $f] 0]\""
}
set fh [open $outdir/build.json w]
puts $fh "{"
puts $fh " \"schema\": \"probe_design_build\","
puts $fh " \"schema_version\": 1,"
puts $fh " \"name\": \"s3a\","
puts $fh " \"part\": \"$part\","
puts $fh " \"vivado\": \"[version -short]\","
puts $fh " \"flip_flop_positions_of_the_site\": \[\"[join $positions {", "}]\"\],"
puts $fh " \"probes\": {"
puts $fh [join $where_json ",\n"]
puts $fh " },"
puts $fh " \"capture\": {\"cell\": \"regs/capture\", \"primitive\": \"CAPTUREE2\", \"oneshot\": \"$oneshot\"},"
puts $fh " \"setup_slack_ns\": $wns,"
puts $fh " \"hold_slack_ns\": $whs,"
puts $fh " \"clock_period_ns\": [get_property PERIOD [get_clocks fclk0]],"
puts $fh " \"bitstream\": {\"file\": \"s3a.bit\", \"sha256\": \"[lindex [exec sha256sum $outdir/s3a.bit] 0]\", \"bytes\": [file size $outdir/s3a.bit]},"
puts $fh " \"sources\": {"
puts $fh [join $src_json ",\n"]
puts $fh " }"
puts $fh "}"
close $fh
puts "S3A BUILD OK -> $outdir/s3a.bit"
