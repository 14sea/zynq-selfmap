# Build the probe design s3b: synthesis, placement, routing, the bitstream, and a record.
#
#   vivado -mode batch -source build_s3b.tcl -tclargs <outdir>
#
# What this script asks Vivado beyond building (docs/s3_plan.md, sections 41 to 43), and it stops
# with an error unless each holds:
#   0. every site the design names exists and is of the kind it is taken for — the 111 of s2b and
#      s3a SLICEM sites, the 111 at the next X SLICEL sites — by Vivado's own word for the site;
#   1. the design has the 1,776 probes, each a flip-flop of its site's kind, of the names the
#      constraints place; exactly one CAPTUREE2; no RAM, shift register, block RAM, FIFO or ROM,
#      inferred or instantiated; and no flip-flop or latch but the probes and those placed.tcl
#      lists — a flip-flop the tools added would hold what something else holds;
#   2. each site has exactly eight flip-flop positions, by Vivado's own list of that site's
#      positions, and each probe sits on the one the constraints give it;
#   3. each probe has the initial value the source gives it;
#   4. every net is routed, and setup and hold timing are met;
#   5. the capture primitive has ONESHOT "FALSE", as Vivado has it after implementation.
# It writes the bitstream and the record, and nothing else that describes the design: no logic
# location file, no mask file, no readback file, no report. The bitstream is an opaque file to
# everything in this repository; its hash says which design was loaded.
#
# What is asked of Vivado's model of the part: for each of the 222 sites, by name, what kind of
# site it is and the names of its positions. Nothing of where anything lies.

set outdir [lindex $argv 0]
set part   xc7z010clg400-1
set here   [file dirname [file normalize [info script]]]
set repo   [file dirname [file dirname $here]]
file mkdir $outdir

# the sites, the probes and the other flip-flops: as in s3b.xdc and in design.json (a test holds them alike)
source $here/placed.tcl

set srcs [list $here/s3b_top.v $here/s3b_regs.v $repo/imported/fabricmap/carrier_axi3_lite.v]
create_project -in_memory -part $part
add_files -norecurse $srcs
add_files -fileset constrs_1 -norecurse $here/s3b.xdc

# no shift register is made of flip-flops, anywhere; the hierarchy is kept so that the cells have their names
synth_design -top s3b_top -part $part -flatten_hierarchy none -no_srlextract
opt_design

# ---- 0. the sites
set kinds {}
foreach {name kind} $sites {
    set found [get_sites -quiet $name]
    if {[llength $found] != 1} { error "$name: [llength $found] sites of that name" }
    set is [get_property SITE_TYPE $found]
    if {$is ne $kind} { error "$name is a $is site, not a $kind site" }
    lappend kinds $name $is
}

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
proc flip_flops {} {
    set out {}
    foreach c [leaves] { if {[regexp {^(FD|LD)} [get_property REF_NAME $c]]} { lappend out [get_property NAME $c] } }
    return [lsort $out]
}
proc check_made_of {placed others} {
    if {[llength [memory_cells]] != 0} { error "the design has memory primitives: [memory_cells]" }
    if {[capture_cells] ne "regs/capture"} { error "the capture primitives of the design are not the one that was instantiated: [capture_cells]" }
    set declared $others
    foreach {cell where} $placed {
        set c [get_cells -quiet $cell]
        if {[llength $c] != 1} { error "$cell: [llength $c] cells of that name" }
        if {[get_property REF_NAME $c] ne [lindex $where 2]} { error "$cell is a [get_property REF_NAME $c], not a [lindex $where 2]" }
        lappend declared $cell
    }
    set declared [lsort $declared]
    set found [flip_flops]
    if {$found ne $declared} {
        set more {}
        set fewer {}
        foreach f $found { if {[lsearch -exact -sorted $declared $f] < 0} { lappend more $f } }
        foreach d $declared { if {[lsearch -exact -sorted $found $d] < 0} { lappend fewer $d } }
        error "the flip-flops of the design are not those the source declares: [llength $found] found, [llength $declared] declared; not declared: [lrange $more 0 9]; not found: [lrange $fewer 0 9]"
    }
    return [llength $found]
}
check_made_of $placed $others

place_design
route_design

# ---- 1 again, after everything that could have changed the netlist
set n_flip_flops [check_made_of $placed $others]

# ---- 2. the flip-flop positions of every site, and where the probes are
set wanted {}
foreach {cell where} $placed { set at([lindex $where 0]) 1; lappend want([lindex $where 0]) [lindex $where 1] }
set positions_json {}
foreach {name kind} $sites {
    set positions {}
    foreach b [get_bels -of_objects [get_sites $name]] {
        set bel [lindex [split [get_property NAME $b] /] end]
        if {[regexp {FF$} $bel]} { lappend positions $bel }
    }
    set positions [lsort $positions]
    if {![info exists want($name)] || [llength $positions] != 8 || $positions ne [lsort $want($name)]} {
        error "the flip-flop positions of $name are {$positions}; the constraints name {[expr {[info exists want($name)] ? [lsort $want($name)] : {}}]}"
    }
    if {![info exists first_positions]} { set first_positions $positions }
    if {$positions ne $first_positions} { error "the flip-flop positions of $name are {$positions}, not {$first_positions} as at the first site" }
}
set where_json {}
set wrong {}
foreach {cell where} $placed {
    set c [get_cells $cell]
    set loc [get_property LOC $c]
    set bel [lindex [split [get_property BEL $c] .] end]
    set init [get_property INIT $c]
    if {$loc ne [lindex $where 0] || $bel ne [lindex $where 1]} { lappend wrong "$cell is on $loc $bel, not on [lindex $where 0] [lindex $where 1]" }
    if {[info exists taken($loc/$bel)]} { lappend wrong "$cell is on $loc $bel, where $taken($loc/$bel) is" }
    set taken($loc/$bel) $cell
    # ---- 3. the initial value, as Vivado has it after implementation
    if {$init ne "1'b[lindex $where 3]"} { lappend wrong "$cell has the initial value $init, not 1'b[lindex $where 3]" }
    lappend where_json "    \"$cell\": {\"site\": \"$loc\", \"bel\": \"$bel\", \"primitive\": \"[get_property REF_NAME $c]\", \"init\": [lindex $where 3]}"
}
if {[llength $wrong] != 0} { error "not as the constraints and the source have them: [join [lrange $wrong 0 9] {; }]" }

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

write_bitstream -force $outdir/s3b.bit

# ---- the record
set src_json {}
foreach f [concat $srcs [list $here/s3b.xdc $here/placed.tcl $here/build_s3b.tcl]] {
    set rel [string range $f [expr {[string length $repo] + 1}] end]
    lappend src_json "    \"$rel\": \"[lindex [exec sha256sum $f] 0]\""
}
set kinds_json {}
foreach {name is} $kinds { lappend kinds_json "    \"$name\": \"$is\"" }
set fh [open $outdir/build.json w]
puts $fh "{"
puts $fh " \"schema\": \"probe_design_build\","
puts $fh " \"schema_version\": 1,"
puts $fh " \"name\": \"s3b\","
puts $fh " \"part\": \"$part\","
puts $fh " \"vivado\": \"[version -short]\","
puts $fh " \"flip_flop_positions_of_every_site\": \[\"[join $first_positions {", "}]\"\],"
puts $fh " \"sites\": {"
puts $fh [join $kinds_json ",\n"]
puts $fh " },"
puts $fh " \"probes\": {"
puts $fh [join $where_json ",\n"]
puts $fh " },"
puts $fh " \"flip_flops\": {\"found\": $n_flip_flops, \"probes\": [expr {[llength $placed] / 2}], \"others\": [llength $others]},"
puts $fh " \"capture\": {\"cell\": \"regs/capture\", \"primitive\": \"CAPTUREE2\", \"oneshot\": \"$oneshot\"},"
puts $fh " \"setup_slack_ns\": $wns,"
puts $fh " \"hold_slack_ns\": $whs,"
puts $fh " \"clock_period_ns\": [get_property PERIOD [get_clocks fclk0]],"
puts $fh " \"bitstream\": {\"file\": \"s3b.bit\", \"sha256\": \"[lindex [exec sha256sum $outdir/s3b.bit] 0]\", \"bytes\": [file size $outdir/s3b.bit]},"
puts $fh " \"sources\": {"
puts $fh [join $src_json ",\n"]
puts $fh " }"
puts $fh "}"
close $fh
puts "S3B BUILD OK -> $outdir/s3b.bit"
