# What this stage asks Vivado about the device itself: the names of its sites for a block RAM of 18 Kb
# (docs/bram_plan.md, sections 23 and 24). As pl/bram_a/list_sites.tcl asked for the sites of 36 Kb, and for the same reason:
# a RAMB18E1 can be placed on no other kind of site, and there is no other source for the name of a site than
# Vivado's model of the part. Nothing else is asked: no tile, no column type, no coordinate but the one in the name.
#
#   vivado -mode batch -source list_sites.tcl -tclargs <out.txt>
#
# The device model is only loaded with a design, so an empty module is synthesised first.
set out  [lindex $argv 0]
set part xc7z010clg400-1
set stub [file join [file dirname $out] bram_b_stub.v]
set fh [open $stub w]
puts $fh "module bram_b_stub (input wire a, output wire y); assign y = a; endmodule"
close $fh
create_project -in_memory -part $part
add_files -norecurse $stub
synth_design -top bram_b_stub -part $part -mode out_of_context
set names {}
# The sites are asked for by their name, as in pl/bram_a/list_sites.tcl: Vivado gives the sites of this kind more
# than one type (2026-12-23: FIFO18E1 and RAMB18E1), and a filter on one type would leave sites out. The types found
# are written beside the count.
set types {}
foreach s [get_sites -filter {NAME =~ RAMB18_X*Y*}] { lappend names [get_property NAME $s]; lappend types [get_property SITE_TYPE $s] }
if {[llength $names] == 0} { error "no site named RAMB18_X*Y* found: the filter is wrong" }
set types [lsort -unique $types]
proc by_xy {a b} {
    regexp {^RAMB18_X(\d+)Y(\d+)$} $a -> ax ay
    regexp {^RAMB18_X(\d+)Y(\d+)$} $b -> bx by
    if {$ax != $bx} { return [expr {$ax - $bx}] }
    return [expr {$ay - $by}]
}
foreach n $names { if {![regexp {^RAMB18_X\d+Y\d+$} $n]} { error "a site with an unexpected name: $n" } }
set fh [open $out w]
puts $fh "# The sites for a block RAM of 18 Kb of $part, as Vivado [version -short] names them; [llength $names] sites, of the type $types. Written by pl/bram_b/list_sites.tcl."
foreach n [lsort -command by_xy $names] { puts $fh $n }
close $fh
file delete $stub
puts "LIST OK: [llength $names] sites -> $out"
