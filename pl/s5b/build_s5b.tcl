# Build the probe design s5b and the members of its family: synthesis, placement, routing, then for each member the
# contents of the LUTs and a bitstream, and one record of all.
#
#   vivado -mode batch -source build_s5b.tcl -tclargs <outdir>
#
# docs/s5_plan.md, section 21. What this script asks Vivado beyond building, and it stops with an error unless each holds:
#   1. the design has exactly the 64 LUTs of placed.tcl and no other cell beside them in their module, one DNA_PORT, and
#      no LUT RAM, shift register, block RAM or FIFO, inferred or instantiated;
#   2. each is on the site and the position the constraints name, each of its six inputs on the pin it is locked to,
#      and each input driven by what placed.tcl says it hangs on: that bit of the address register, or that LUT;
#   3. every net is routed, and setup and hold timing are met;
#   4. for every member: each LUT holds the member's word when the bitstream is written, and where every cell of the
#      design is, what the other cells hold, and how every net is routed is what it was when the design was routed.
# It writes the bitstreams and the record, and nothing else that describes the design: no logic location file, no
# mask file, no readback file, no report. A bitstream is an opaque file to everything in this repository; its hash
# says which member was loaded.

set outdir [lindex $argv 0]
set part   xc7z010clg400-1
set here   [file dirname [file normalize [info script]]]
set repo   [file dirname [file dirname $here]]
file mkdir $outdir

# cell -> {site, LUT position} by LUT number, the pins, and what each input hangs on; member -> 64 words: written by
# make_s5b.py, as s5b.xdc, s5b_luts.v and design.json are (a test holds them alike).
source $here/placed.tcl
source $here/members.tcl

set srcs [list $here/s5b_top.v $here/s5b_regs.v $here/s5b_luts.v $repo/imported/fabricmap/carrier_axi3_lite.v]
create_project -in_memory -part $part
add_files -norecurse $srcs
add_files -fileset constrs_1 -norecurse $here/s5b.xdc

# no shift register is made of flip-flops, anywhere; the hierarchy is kept so that the cells have their names
synth_design -top s5b_top -part $part -flatten_hierarchy none -no_srlextract
opt_design
place_design
route_design

# ---- 1. the probe LUTs, and no memory
foreach c [get_cells -hierarchical -filter {IS_PRIMITIVE}] {
    if {[regexp {^(RAM|SRL|FIFO|ROM)} [get_property REF_NAME $c]]} { error "a memory in the design: $c" }
}
set probes {}
foreach {cell where} $placed {
    set c [get_cells -hierarchical -filter [format {NAME == "%s"} $cell]]
    if {[llength $c] != 1 || [get_property REF_NAME $c] ne "LUT6"} { error "$cell: not one LUT6 of that name" }
    lappend probes $c
}
if {[llength $probes] != 64} { error "[llength $probes] probe LUTs" }
set beside [get_cells -hierarchical -filter {NAME =~ regs/luts/*}]
if {[llength $beside] != 64} { error "[llength $beside] cells in the module of the probe LUTs: one was made twice, or something was put beside them" }
set dna [get_cells -hierarchical -filter {REF_NAME == DNA_PORT}]
if {[llength $dna] != 1} { error "[llength $dna] DNA_PORT" }

# ---- 2. where each is, and its pins
set where_json {}
set misplaced {}
foreach {cell where} $placed c $probes {
    set loc [get_property LOC $c]
    set bel [lindex [split [get_property BEL $c] .] end]
    if {$loc ne [lindex $where 0] || $bel ne [lindex $where 1]} { lappend misplaced "$cell is on $loc $bel, not on $where" }
    if {[info exists taken($loc,$bel)]} { lappend misplaced "$cell shares $loc $bel with $taken($loc,$bel)" }
    set taken($loc,$bel) $cell
    foreach {in pin} $pins {
        set on [get_bel_pins -of_objects [get_pins -of_objects $c -filter "REF_PIN_NAME == $in"]]
        if {[llength $on] != 1 || [lindex [split $on /] end] ne $pin} { lappend misplaced "$cell: $in is on {$on}, not on $pin" }
    }
    lappend where_json "    \"$cell\": {\"site\": \"$loc\", \"bel\": \"$bel\"}"
}
# what each input hangs on: the one pin that drives its net is the output of that LUT, or of that bit of the address register
if {[llength $hangs] != 384} { error "[llength $hangs] inputs in placed.tcl" }
set at 0
foreach {cell where} $placed c $probes {
    foreach {in pin} $pins {
        set want [lindex $hangs $at]
        incr at
        set from [get_pins -quiet -leaf -of_objects [get_nets -of_objects [get_pins -of_objects $c -filter "REF_PIN_NAME == $in"]] -filter {DIRECTION == OUT}]
        set by [expr {[llength $from] == 1 ? [get_property NAME [get_cells -of_objects $from]] : "[llength $from] pins"}]
        set is [expr {[string index $want 0] eq "l" ? "regs/luts/lut[string range $want 1 end]" : "regs/lut_addr_reg\[[string range $want 1 end]\]"}]
        if {$by ne $is} { lappend misplaced "$cell: $in is driven by $by, not by $is" }
    }
}
if {[llength $misplaced] != 0} { error "not where the constraints put them: [join [lrange $misplaced 0 9] {; }] ([llength $misplaced])" }

# ---- 3. routed, and in time
set unrouted [get_nets -hierarchical -quiet -filter {ROUTE_STATUS == UNROUTED || ROUTE_STATUS == PARTIAL || ROUTE_STATUS == CONFLICTS || ROUTE_STATUS == ANTENNAS}]
if {[llength $unrouted] != 0} { error "[llength $unrouted] net(s) not routed: [lrange $unrouted 0 4]" }
set setup [get_timing_paths -max_paths 1 -nworst 1 -setup]
set hold  [get_timing_paths -max_paths 1 -nworst 1 -hold]
if {[llength $setup] != 1 || [llength $hold] != 1} { error "no timing path found: the clock constraint did not take" }
set wns [get_property SLACK $setup]
set whs [get_property SLACK $hold]
if {$wns < 0 || $whs < 0} { error "timing is not met: setup slack $wns ns, hold slack $whs ns" }

# ---- 4. the members
# Everything of the design but what the probe LUTs hold: where each cell is and what every other LUT holds, and the route of
# every net. Compared in this script as text; it is written nowhere.
foreach c $probes { set is_probe([get_property NAME $c]) 1 }
proc as_built {} {
    upvar #0 is_probe is_probe
    set out {}
    foreach c [lsort -dictionary [get_cells -hierarchical -filter {IS_PRIMITIVE}]] {
        set name [get_property NAME $c]
        lappend out $name [get_property LOC $c] [get_property BEL $c] [get_property -quiet LOCK_PINS $c]
        if {![info exists is_probe($name)]} { lappend out [get_property -quiet INIT $c] }
    }
    foreach n [lsort -dictionary [get_nets -hierarchical]] { lappend out [get_property NAME $n] [get_property ROUTE_STATUS $n] [get_property -quiet ROUTE $n] }
    return $out
}
set routed [as_built]
set bits_json {}
foreach {member words} $members {
    if {[llength $words] != 64} { error "$member: [llength $words] words" }
    foreach c $probes w $words { set_property INIT "64'h$w" $c }
    foreach c $probes w $words {
        if {![string equal -nocase [get_property INIT $c] "64'h$w"]} { error "$member: $c holds [get_property INIT $c], not $w" }
    }
    if {[as_built] ne $routed} { error "$member: something other than the contents of the LUTs has changed" }
    write_bitstream -force $outdir/s5b_$member.bit
    if {[as_built] ne $routed} { error "$member: something has changed in writing the bitstream" }
    set f $outdir/s5b_$member.bit
    lappend bits_json "    \"$member\": {\"file\": \"s5b_$member.bit\", \"sha256\": \"[lindex [exec sha256sum $f] 0]\", \"bytes\": [file size $f]}"
}

# ---- the record
set src_json {}
foreach f [concat $srcs [list $here/s5b.xdc $here/placed.tcl $here/members.tcl $here/build_s5b.tcl]] {
    set rel [string range $f [expr {[string length $repo] + 1}] end]
    lappend src_json "    \"$rel\": \"[lindex [exec sha256sum $f] 0]\""
}
set fh [open $outdir/build.json w]
puts $fh "{"
puts $fh " \"schema\": \"probe_design_family_build\","
puts $fh " \"schema_version\": 1,"
puts $fh " \"name\": \"s5b\","
puts $fh " \"part\": \"$part\","
puts $fh " \"vivado\": \"[version -short]\","
puts $fh " \"probe_luts\": {"
puts $fh [join $where_json ",\n"]
puts $fh " },"
puts $fh " \"setup_slack_ns\": $wns,"
puts $fh " \"hold_slack_ns\": $whs,"
puts $fh " \"clock_period_ns\": [get_property PERIOD [get_clocks fclk0]],"
puts $fh " \"members\": {"
puts $fh [join $bits_json ",\n"]
puts $fh " },"
puts $fh " \"sources\": {"
puts $fh [join $src_json ",\n"]
puts $fh " }"
puts $fh "}"
close $fh
puts "S5B BUILD OK -> $outdir"
