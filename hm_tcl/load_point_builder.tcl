# HyperMesh 2019 load point builder.
# Run this script inside HyperMesh Tcl after placing load_points_for_hm.csv in the working directory.

package require Tk

set ::fsa(load_points_csv) "load_points_for_hm.csv"
set ::fsa(mapping_csv) "load_point_mapping.csv"
set ::fsa(model_node_renumber_start_id) 10000
set ::fsa(rbe2_start_id) 9001001
set ::fsa(points) {}
set ::fsa(index) 0
set ::fsa(mapping_rows) {}

proc fsa_log {message} {
    puts "[clock format [clock seconds] -format {%Y-%m-%d %H:%M:%S}] $message"
}

proc fsa_csv_split {line} {
    set result {}
    set field ""
    set in_quotes 0
    set len [string length $line]
    for {set i 0} {$i < $len} {incr i} {
        set ch [string index $line $i]
        if {$ch eq "\""} {
            if {$in_quotes && $i + 1 < $len && [string index $line [expr {$i + 1}]] eq "\""} {
                append field "\""
                incr i
            } else {
                set in_quotes [expr {!$in_quotes}]
            }
        } elseif {$ch eq "," && !$in_quotes} {
            lappend result $field
            set field ""
        } else {
            append field $ch
        }
    }
    lappend result $field
    return $result
}

proc fsa_csv_escape {value} {
    set value [string map {"\"" "\"\""} $value]
    if {[string match "*,*" $value] || [string match "*\"*" $value] || [string match "*\n*" $value]} {
        return "\"$value\""
    }
    return $value
}

proc fsa_read_points {path} {
    if {![file exists $path]} {
        error "Input CSV not found: $path"
    }
    set fp [open $path r]
    fconfigure $fp -encoding utf-8
    set raw_header [gets $fp]
    regsub {^\uFEFF} $raw_header "" raw_header
    set header [fsa_csv_split $raw_header]
    set expected {point_index point_key name_cn name_en x y z target_node_id}
    if {$header ne $expected} {
        close $fp
        error "CSV header mismatch. Expected '$expected', got '$header'"
    }
    set rows {}
    while {[gets $fp line] >= 0} {
        if {[string trim $line] eq ""} {
            continue
        }
        set values [fsa_csv_split $line]
        set row {}
        foreach key $expected value $values {
            dict set row $key $value
        }
        lappend rows $row
    }
    close $fp
    return $rows
}

proc fsa_prepare_components {} {
    catch {*collectorcreateonly components "AUTO_LOAD_NODES" "" 11}
    catch {*collectorcreateonly components "AUTO_LOAD_RBE2" "" 12}
}

proc fsa_renumber_existing_nodes {} {
    set answer [tk_messageBox -type yesno -icon question -title "Initialize node IDs" -message "Renumber existing model nodes from $::fsa(model_node_renumber_start_id)? This keeps load node IDs free."]
    if {$answer ne "yes"} {
        fsa_log "User skipped existing node renumber."
        return
    }
    catch {*createmark nodes 1 "all"} err
    if {[info exists err] && $err ne ""} {
        fsa_log "Node mark command result: $err"
    }
    if {[catch {*renumbersolverid nodes 1 $::fsa(model_node_renumber_start_id) 1 0 0 0 0} err]} {
        tk_messageBox -icon warning -message "Could not renumber nodes automatically: $err"
        fsa_log "Renumber failed: $err"
    } else {
        fsa_log "Existing nodes renumbered from $::fsa(model_node_renumber_start_id)."
    }
}

proc fsa_create_load_node {point} {
    set node_id [dict get $point target_node_id]
    set x [dict get $point x]
    set y [dict get $point y]
    set z [dict get $point z]
    if {[catch {*createnode $x $y $z 0 0 0} err]} {
        error "Create node failed for [dict get $point point_key]: $err"
    }
    catch {*createmark nodes 1 -1}
    catch {*renumbersolverid nodes 1 $node_id 1 0 0 0 0}
    catch {*currentcollector components "AUTO_LOAD_NODES"}
    catch {*movemark nodes 1 "AUTO_LOAD_NODES"}
}

proc fsa_create_all_load_nodes {} {
    foreach point $::fsa(points) {
        fsa_create_load_node $point
    }
}

proc fsa_selected_nodes {} {
    catch {*createmarkpanel nodes 1 "Select frame connection nodes, then click proceed."}
    set nodes {}
    if {![catch {hm_getmark nodes 1} nodes]} {
        return $nodes
    }
    return {}
}

proc fsa_current_point {} {
    return [lindex $::fsa(points) $::fsa(index)]
}

proc fsa_refresh_ui {} {
    set total [llength $::fsa(points)]
    if {$::fsa(index) >= $total} {
        set ::fsa(status_text) "All points completed. Save mapping and exit."
        return
    }
    set point [fsa_current_point]
    set ::fsa(status_text) "Progress: [expr {$::fsa(index) + 1}] / $total"
    set ::fsa(point_text) "point_key: [dict get $point point_key]\nname_cn: [dict get $point name_cn]\nname_en: [dict get $point name_en]\nload_node_id: [dict get $point target_node_id]\nx/y/z: [dict get $point x], [dict get $point y], [dict get $point z]"
    catch {*createmark nodes 1 [dict get $point target_node_id]}
    catch {*maskentitymark nodes 1 0}
    catch {*windowcenter [dict get $point x] [dict get $point y] [dict get $point z]}
}

proc fsa_append_mapping {point rbe2_id connected status} {
    set row [dict create \
        point_key [dict get $point point_key] \
        name_cn [dict get $point name_cn] \
        name_en [dict get $point name_en] \
        load_node_id [dict get $point target_node_id] \
        rbe2_id $rbe2_id \
        connected_node_ids [join $connected " "] \
        status $status]
    lappend ::fsa(mapping_rows) $row
}

proc fsa_create_rbe2 {} {
    if {$::fsa(index) >= [llength $::fsa(points)]} {
        return
    }
    set point [fsa_current_point]
    set connected [fsa_selected_nodes]
    if {[llength $connected] == 0} {
        tk_messageBox -icon error -message "No frame connection nodes selected. Select nodes manually before creating RBE2."
        return
    }
    set rbe2_id [expr {$::fsa(rbe2_start_id) + $::fsa(index)}]
    set load_node_id [dict get $point target_node_id]
    catch {*currentcollector components "AUTO_LOAD_RBE2"}
    if {[catch {*rigidlink $rbe2_id $load_node_id $connected 123456} err]} {
        tk_messageBox -icon error -message "RBE2 creation failed: $err"
        fsa_log "RBE2 failed for [dict get $point point_key]: $err"
        return
    }
    fsa_append_mapping $point $rbe2_id $connected "OK"
    incr ::fsa(index)
    fsa_refresh_ui
}

proc fsa_skip_point {} {
    if {$::fsa(index) >= [llength $::fsa(points)]} {
        return
    }
    fsa_append_mapping [fsa_current_point] "" {} "SKIPPED"
    incr ::fsa(index)
    fsa_refresh_ui
}

proc fsa_save_mapping {} {
    set fp [open $::fsa(mapping_csv) w]
    fconfigure $fp -encoding utf-8
    puts $fp "\ufeffpoint_key,name_cn,name_en,load_node_id,rbe2_id,connected_node_ids,status"
    foreach row $::fsa(mapping_rows) {
        set fields {}
        foreach key {point_key name_cn name_en load_node_id rbe2_id connected_node_ids status} {
            lappend fields [fsa_csv_escape [dict get $row $key]]
        }
        puts $fp [join $fields ","]
    }
    close $fp
    tk_messageBox -icon info -message "Mapping saved to $::fsa(mapping_csv)"
}

proc fsa_exit {} {
    fsa_save_mapping
    destroy .fsa
}

proc fsa_build_ui {} {
    toplevel .fsa
    wm title .fsa "Frame Load Point Builder"
    label .fsa.status -textvariable ::fsa(status_text) -anchor w
    label .fsa.point -textvariable ::fsa(point_text) -justify left -anchor w
    button .fsa.create -text "Create RBE2 from manual selection" -command fsa_create_rbe2
    button .fsa.skip -text "Skip current point" -command fsa_skip_point
    button .fsa.save -text "Save mapping" -command fsa_save_mapping
    button .fsa.exit -text "Save and exit" -command fsa_exit
    grid .fsa.status -row 0 -column 0 -columnspan 2 -sticky ew -padx 8 -pady 6
    grid .fsa.point -row 1 -column 0 -columnspan 2 -sticky ew -padx 8 -pady 6
    grid .fsa.create -row 2 -column 0 -sticky ew -padx 8 -pady 4
    grid .fsa.skip -row 2 -column 1 -sticky ew -padx 8 -pady 4
    grid .fsa.save -row 3 -column 0 -sticky ew -padx 8 -pady 4
    grid .fsa.exit -row 3 -column 1 -sticky ew -padx 8 -pady 4
    grid columnconfigure .fsa 0 -weight 1
    grid columnconfigure .fsa 1 -weight 1
}

set ::fsa(points) [fsa_read_points $::fsa(load_points_csv)]
if {[llength $::fsa(points)] == 0} {
    error "No load points found in $::fsa(load_points_csv)"
}
fsa_prepare_components
fsa_renumber_existing_nodes
fsa_create_all_load_nodes
fsa_build_ui
fsa_refresh_ui
fsa_log "Frame load point builder initialized with [llength $::fsa(points)] points."
