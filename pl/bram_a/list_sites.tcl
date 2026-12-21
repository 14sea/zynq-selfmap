# What this stage asks Vivado about the device itself: the names of its sites for a block RAM of 36 Kb
# (docs/bram_plan.md, section 2). As pl/s2a/list_sites.tcl asked for the SLICEM sites, and for the same reason:
# a RAMB36E1 can be placed on no other kind of site, and there is no other source for the name of a site than
# Vivado's model of the part. Nothing else is asked: no tile, no column type, no coordinate but the one in the name.
#
#   vivado -mode batch -source list_sites.tcl -tclargs <out.txt>
#
# The device model is only loaded with a design, so an empty module is synthesised first.
set out  [lindex $argv 0]
set part xc7z010clg400-1
set stub [file join [file dirname $out] bram_a_stub.v]
set fh [open $stub w]
puts $fh "module bram_a_stub (input wire a, output wire y); assign y = a; endmodule"
close $fh
create_project -in_memory -part $part
add_files -norecurse $stub
synth_design -top bram_a_stub -part $part -mode out_of_context
set names {}
# The sites are asked for by their name: Vivado gives a site of this kind a type of its own that also takes a FIFO
# (a filter on SITE_TYPE == RAMB36E1 finds none: 2026-12-21). The type each has is written beside the count.
set types {}
foreach s [get_sites -filter {NAME =~ RAMB36_X*Y*}] { lappend names [get_property NAME $s]; lappend types [get_property SITE_TYPE $s] }
if {[llength $names] == 0} { error "no site named RAMB36_X*Y* found: the filter is wrong" }
set types [lsort -unique $types]
proc by_xy {a b} {
    regexp {^RAMB36_X(\d+)Y(\d+)$} $a -> ax ay
    regexp {^RAMB36_X(\d+)Y(\d+)$} $b -> bx by
    if {$ax != $bx} { return [expr {$ax - $bx}] }
    return [expr {$ay - $by}]
}
foreach n $names { if {![regexp {^RAMB36_X\d+Y\d+$} $n]} { error "a site with an unexpected name: $n" } }
set fh [open $out w]
puts $fh "# The sites for a block RAM of 36 Kb of $part, as Vivado [version -short] names them; [llength $names] sites, of the type $types. Written by pl/bram_a/list_sites.tcl."
foreach n [lsort -command by_xy $names] { puts $fh $n }
close $fh
file delete $stub
puts "LIST OK: [llength $names] sites -> $out"
