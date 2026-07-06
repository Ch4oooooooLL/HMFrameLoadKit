# HyperMesh 2019 load point helper.
# ASCII-only Tcl source. Chinese UI strings use \uXXXX escapes for Tcl 8.5 source-encoding safety.

package require Tk

catch {fconfigure stdout -encoding system}
catch {fconfigure stderr -encoding system}

set ::fsa(load_points_csv) "load_points_for_hm.csv"
set ::fsa(mapping_csv) "load_point_mapping.csv"
set ::fsa(model_node_renumber_start_id) 10000
set ::fsa(rbe2_start_id) 9001001
if {[info exists ::env(HMFLK_LOAD_POINTS_CSV)] && $::env(HMFLK_LOAD_POINTS_CSV) ne ""} {
    set ::fsa(load_points_csv) $::env(HMFLK_LOAD_POINTS_CSV)
}
if {[info exists ::env(HMFLK_MAPPING_CSV)] && $::env(HMFLK_MAPPING_CSV) ne ""} {
    set ::fsa(mapping_csv) $::env(HMFLK_MAPPING_CSV)
}
if {[info exists ::env(HMFLK_MODEL_NODE_RENUMBER_START_ID)] && $::env(HMFLK_MODEL_NODE_RENUMBER_START_ID) ne ""} {
    set ::fsa(model_node_renumber_start_id) $::env(HMFLK_MODEL_NODE_RENUMBER_START_ID)
}
if {[info exists ::env(HMFLK_RBE2_START_ID)] && $::env(HMFLK_RBE2_START_ID) ne ""} {
    set ::fsa(rbe2_start_id) $::env(HMFLK_RBE2_START_ID)
}

set ::fsa(points) {}
set ::fsa(index) 0
set ::fsa(renumber_done) 0
set ::fsa(summary_text) ""
set ::fsa(point_text) ""
set ::fsa(status_text) ""
set ::fsa(message_text) ""
set ::fsa(case_aware) 0

array set ::fsa_state {}

set ::fsa(ui_font) [list "Microsoft YaHei UI" 9]
set ::fsa(ui_font_bold) [list "Microsoft YaHei UI" 9 bold]
catch {
    set ::fsa(ui_font) [font create fsa_ui_font -family "Microsoft YaHei UI" -size 9]
    set ::fsa(ui_font_bold) [font create fsa_ui_font_bold -family "Microsoft YaHei UI" -size 9 -weight bold]
    option add *Font $::fsa(ui_font)
}

proc fsa_text {key} {
    array set text {
        app_title "\u8f66\u67b6\u8f7d\u8377\u70b9\u8f85\u52a9\u5de5\u5177"
        setup_title "\u51c6\u5907\u754c\u9762"
        task_title "\u9010\u70b9\u5904\u7406"
        input_csv_not_found "\u672a\u627e\u5230\u8f93\u5165 CSV: %s"
        csv_header_mismatch "CSV \u8868\u5934\u4e0d\u5339\u914d\u3002\u671f\u671b '%s'\uff0c\u5b9e\u9645 '%s'"
        work_root "\u5de5\u4f5c\u76ee\u5f55\uff1a%s"
        points_csv "\u70b9\u4f4d CSV\uff1a%s"
        mapping_csv "\u6620\u5c04\u8f93\u51fa\uff1a%s"
        point_count "\u70b9\u4f4d\u6570\u91cf\uff1a%s"
        model_node_count "\u5f53\u524d\u6a21\u578b\u8282\u70b9\u6570\uff1a%s"
        renumber_start "\u6a21\u578b\u8282\u70b9\u91cd\u7f16\u53f7\u8d77\u59cb ID\uff1a%s"
        load_id_range "\u8f7d\u8377\u8282\u70b9 ID\uff1a%s - %s"
        rbe2_start "RBE2 \u8d77\u59cb ID\uff1a%s"
        renumber_state "\u91cd\u6392 ID \u72b6\u6001\uff1a%s"
        not_done "\u672a\u6267\u884c"
        done "\u5df2\u6267\u884c"
        target_check "\u76ee\u6807\u8f7d\u8377\u8282\u70b9 ID \u68c0\u67e5\uff1a%s"
        no_conflict "\u672a\u53d1\u73b0\u660e\u663e\u51b2\u7a81"
        possible_conflict "\u53d1\u73b0\u53ef\u80fd\u51b2\u7a81\uff0c\u8bf7\u5148\u91cd\u6392\u6a21\u578b\u8282\u70b9 ID\u3002"
        renumber_btn "\u91cd\u6392\u6a21\u578b\u8282\u70b9 ID"
        refresh_btn "\u5237\u65b0\u4fe1\u606f"
        reload_btn "\u91cd\u65b0\u8bfb\u53d6\u70b9\u4f4d"
        start_btn "\u5f00\u59cb\u4efb\u52a1"
        renumber_hint "\u8bf7\u5148\u5bfc\u5165\u6a21\u578b\uff0c\u518d\u70b9\u51fb\u91cd\u6392\u6a21\u578b\u8282\u70b9 ID\u3002"
        renumber_question "\u662f\u5426\u4ece %s \u5f00\u59cb\u91cd\u7f16\u53f7\u5df2\u6709\u6a21\u578b\u8282\u70b9\uff1f"
        renumber_done_msg "\u91cd\u6392\u5b8c\u6210\u3002"
        renumber_failed "\u91cd\u7f16\u53f7\u5931\u8d25\uff1a%s"
        node_mark_result "\u8282\u70b9 mark \u547d\u4ee4\u7ed3\u679c\uff1a%s"
        prev_btn "\u4e0a\u4e00\u4e2a\u70b9"
        next_btn "\u4e0b\u4e00\u4e2a\u70b9"
        create_temp_btn "\u521b\u5efa\u4e34\u65f6\u8282\u70b9"
        open_rbe2_btn "\u5b9a\u4f4d\u5e76\u6253\u5f00 RBE2 \u539f\u751f\u9762\u677f"
        complete_btn "\u5b8c\u6210\u5f53\u524d\u70b9"
        delete_temp_btn "\u5220\u9664\u4e34\u65f6\u8282\u70b9"
        save_mapping_btn "\u4fdd\u5b58\u6620\u5c04\u8868"
        exit_btn "\u9000\u51fa"
        info_section "\u4fe1\u606f"
        action_section "\u64cd\u4f5c"
        status_section "\u72b6\u6001"
        setup_section "\u51c6\u5907\u4fe1\u606f"
        must_complete "\u5f53\u524d\u70b9\u672a\u5b8c\u6210\uff0c\u8bf7\u5148\u5b8c\u6210\u5f53\u524d\u70b9\u6216\u5220\u9664\u4e34\u65f6\u8282\u70b9\u3002"
        already_done "\u6b64\u70b9\u5df2\u5b8c\u6210\u3002"
        temp_created "\u4e34\u65f6\u8282\u70b9\u5df2\u521b\u5efa\uff1a%s"
        create_node_failed "\u4e3a %s \u521b\u5efa\u8282\u70b9\u5931\u8d25\uff1a%s"
        need_temp "\u8bf7\u5148\u521b\u5efa\u4e34\u65f6\u8282\u70b9\u3002"
        rbe2_native_hint "\u5df2\u5b9a\u4f4d\u5e76\u9ad8\u4eae\u4e34\u65f6\u8282\u70b9\u3002\u82e5 RBE2 \u9762\u677f\u672a\u81ea\u52a8\u6253\u5f00\uff0c\u8bf7\u5728 HyperMesh \u4e2d\u624b\u52a8\u8fdb\u5165 RBE2 \u9762\u677f\uff0c\u5c06\u5f53\u524d\u4e34\u65f6\u8282\u70b9\u4f5c\u4e3a\u4e3b\u8282\u70b9\uff0c\u9009\u62e9\u6a21\u578b\u8fde\u63a5\u8282\u70b9\u540e\u4e2d\u952e\u521b\u5efa\u3002"
        rbe2_panel_opened "\u5df2\u6253\u5f00 RBE2 \u539f\u751f\u9762\u677f\uff1b\u8bf7\u9009\u62e9\u4e34\u65f6\u8282\u70b9\u4f5c\u4e3a\u4e3b\u8282\u70b9\uff0c\u518d\u9009\u62e9\u6a21\u578b\u8282\u70b9\u5e76\u4e2d\u952e\u521b\u5efa\u3002"
        rbe2_panel_failed "\u672a\u80fd\u81ea\u52a8\u6253\u5f00 RBE2 \u9762\u677f\uff0c\u8bf7\u5728 HyperMesh \u4e2d\u624b\u52a8\u8fdb\u5165 RBE2 \u9762\u677f\u3002"
        located_temp "\u5df2\u5b9a\u4f4d\u4e34\u65f6\u8282\u70b9\u3002"
        no_new_rbe2 "\u672a\u68c0\u6d4b\u5230\u65b0\u5efa RBE2\uff0c\u662f\u5426\u4ecd\u5c06\u5f53\u524d\u70b9\u6807\u8bb0\u4e3a\u5b8c\u6210\uff1f"
        complete_msg "\u5f53\u524d\u70b9\u5b8c\u6210\uff1a%s -> %s"
        all_complete "\u6240\u6709\u70b9\u5df2\u5b8c\u6210\u3002"
        temp_deleted "\u4e34\u65f6\u8282\u70b9\u5df2\u5220\u9664\u3002"
        no_temp_delete "\u6ca1\u6709\u53ef\u5220\u9664\u7684\u4e34\u65f6\u8282\u70b9\u3002"
        point_info "\u70b9\u4f4d\u4fe1\u606f\n\u5de5\u51b5: %s %s\npoint_key: %s\n\u4e2d\u6587\u540d: %s\n\u82f1\u6587\u540d: %s\n\u76ee\u6807 ID: %s\n\u4e34\u65f6\u8282\u70b9: %s\n\u72b6\u6001: %s\n\u5750\u6807: %s, %s, %s"
        pending "\u5f85\u5904\u7406"
        processing "\u5904\u7406\u4e2d"
        completed "\u5df2\u5b8c\u6210"
        first_point "\u5df2\u7ecf\u662f\u7b2c\u4e00\u4e2a\u70b9\u3002"
        last_point "\u5df2\u7ecf\u662f\u6700\u540e\u4e00\u4e2a\u70b9\u3002"
        mapping_saved "\u6620\u5c04\u8868\u5df2\u4fdd\u5b58\u5230 %s"
        mapping_saved_short "\u6620\u5c04\u8868\u5df2\u4fdd\u5b58\u3002"
        ready "\u5c31\u7eea\u3002"
        initialized "\u8f66\u67b6\u8f7d\u8377\u70b9\u8f85\u52a9\u5de5\u5177\u5df2\u521d\u59cb\u5316\uff0c\u5171 %s \u4e2a\u8f7d\u8377\u70b9\u3002"
    }
    return [subst -nocommands -novariables $text($key)]
}

proc fsa_set_message {message} {
    set ::fsa(message_text) $message
}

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
        error [format [fsa_text input_csv_not_found] $path]
    }
    set fp [open $path r]
    fconfigure $fp -encoding utf-8
    set raw_header [gets $fp]
    regsub {^\uFEFF} $raw_header "" raw_header
    set header [fsa_csv_split $raw_header]
    set expected_legacy {point_index point_key name_cn name_en x y z target_node_id}
    set expected_case {case_index case_name point_index point_key name_cn name_en x y z target_node_id}
    if {$header eq $expected_case} {
        set expected $expected_case
        set ::fsa(case_aware) 1
    } elseif {$header eq $expected_legacy} {
        set expected $expected_legacy
        set ::fsa(case_aware) 0
    } else {
        close $fp
        error [format [fsa_text csv_header_mismatch] "$expected_case or $expected_legacy" $header]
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
        if {!$::fsa(case_aware)} {
            dict set row case_index ""
            dict set row case_name ""
        }
        lappend rows $row
    }
    close $fp
    return $rows
}

proc fsa_state_init {} {
    global fsa_state
    array unset fsa_state
    array set fsa_state {}
    set count [llength $::fsa(points)]
    for {set i 0} {$i < $count} {incr i} {
        set fsa_state(status,$i) "pending"
        set fsa_state(temp_node,$i) ""
        set fsa_state(load_node,$i) ""
        set fsa_state(rbe2_id,$i) ""
        set fsa_state(connected,$i) ""
        set fsa_state(elem_snapshot,$i) {}
    }
}

proc fsa_prepare_components {} {
    catch {*collectorcreateonly components "AUTO_LOAD_NODES" "" 11}
    catch {*collectorcreateonly components "AUTO_LOAD_RBE2" "" 12}
}

proc fsa_all_entities {entity_type} {
    set values {}
    catch {*createmark $entity_type 1 "all"}
    catch {set values [hm_getmark $entity_type 1]}
    return $values
}

proc fsa_model_node_count {} {
    return [llength [fsa_all_entities nodes]]
}

proc fsa_list_diff {new_values old_values} {
    array set old_map {}
    foreach item $old_values {
        set old_map($item) 1
    }
    set result {}
    foreach item $new_values {
        if {![info exists old_map($item)]} {
            lappend result $item
        }
    }
    return $result
}

proc fsa_mark_node {node_id} {
    catch {*clearmark nodes 1}
    if {$node_id eq "" || $node_id eq "AUTO"} {
        return 0
    }
    if {[catch {hm_createmark nodes 1 "by id" $node_id}]} {
        if {[catch {*createmark nodes 1 $node_id}]} {
            return 0
        }
    }
    return 1
}

proc fsa_show_node {node_id point} {
    if {[fsa_mark_node $node_id]} {
        catch {hm_highlightmark nodes 1 high}
        catch {*findmark nodes 1 1 1 nodes 0 2}
    }
    catch {*windowcenter [dict get $point x] [dict get $point y] [dict get $point z]}
}

proc fsa_latest_created_node {before_nodes} {
    set node_id ""
    catch {set node_id [hm_latestentityid nodes]}
    if {$node_id eq "" || $node_id eq "0"} {
        set new_nodes [fsa_list_diff [fsa_all_entities nodes] $before_nodes]
        if {[llength $new_nodes] > 0} {
            set node_id [lindex $new_nodes end]
        }
    }
    if {$node_id eq "" || $node_id eq "0"} {
        return "AUTO"
    }
    return $node_id
}

proc fsa_renumber_node {node_id target_id} {
    if {![fsa_mark_node $node_id]} {
        error "Could not mark node $node_id for renumber."
    }
    if {[catch {*renumber nodes 1 $target_id 1 0 0} err]} {
        if {[catch {*renumbersolverid nodes 1 $target_id 1 0 0 0 0} err2]} {
            error $err2
        }
    }
    catch {*clearmark nodes 1}
    return 1
}

proc fsa_current_point {} {
    return [lindex $::fsa(points) $::fsa(index)]
}

proc fsa_point_by_index {idx} {
    return [lindex $::fsa(points) $idx]
}

proc fsa_status_text {status} {
    if {$status eq "done"} {
        return [fsa_text completed]
    }
    if {$status eq "processing"} {
        return [fsa_text processing]
    }
    return [fsa_text pending]
}

proc fsa_current_is_locked {} {
    global fsa_state
    set idx $::fsa(index)
    return [expr {[info exists fsa_state(status,$idx)] && $fsa_state(status,$idx) eq "processing"}]
}

proc fsa_check_target_conflicts {} {
    set conflict 0
    foreach point $::fsa(points) {
        set target [dict get $point target_node_id]
        set nodes {}
        catch {*createmark nodes 1 $target}
        catch {set nodes [hm_getmark nodes 1]}
        if {[llength $nodes] > 0} {
            set conflict 1
            break
        }
    }
    if {$conflict} {
        return [fsa_text possible_conflict]
    }
    return [fsa_text no_conflict]
}

proc fsa_update_summary {} {
    set count [llength $::fsa(points)]
    if {$count > 0} {
        set first [dict get [lindex $::fsa(points) 0] target_node_id]
        set last [dict get [lindex $::fsa(points) [expr {$count - 1}]] target_node_id]
    } else {
        set first "-"
        set last "-"
    }
    set root [file dirname [file dirname $::fsa(load_points_csv)]]
    if {$::fsa(renumber_done)} {
        set renumber_state [fsa_text done]
    } else {
        set renumber_state [fsa_text not_done]
    }
    set conflict_text [fsa_check_target_conflicts]
    set lines [list \
        [format [fsa_text work_root] $root] \
        [format [fsa_text points_csv] $::fsa(load_points_csv)] \
        [format [fsa_text mapping_csv] $::fsa(mapping_csv)] \
        [format [fsa_text point_count] $count] \
        [format [fsa_text model_node_count] [fsa_model_node_count]] \
        [format [fsa_text renumber_start] $::fsa(model_node_renumber_start_id)] \
        [format [fsa_text load_id_range] $first $last] \
        [format [fsa_text rbe2_start] $::fsa(rbe2_start_id)] \
        [format [fsa_text renumber_state] $renumber_state] \
        [format [fsa_text target_check] $conflict_text]]
    set ::fsa(summary_text) [join $lines "\n"]
}

proc fsa_reload_points {} {
    set ::fsa(points) [fsa_read_points $::fsa(load_points_csv)]
    fsa_state_init
    set ::fsa(index) 0
    fsa_update_summary
    fsa_log [format [fsa_text initialized] [llength $::fsa(points)]]
}

proc fsa_renumber_existing_nodes {} {
    set answer [tk_messageBox -type yesno -icon question -title [fsa_text renumber_btn] -message [format [fsa_text renumber_question] $::fsa(model_node_renumber_start_id)]]
    if {$answer ne "yes"} {
        return
    }
    catch {*createmark nodes 1 "all"} err
    if {[info exists err] && $err ne ""} {
        fsa_log [format [fsa_text node_mark_result] $err]
    }
    if {[catch {*renumbersolverid nodes 1 $::fsa(model_node_renumber_start_id) 1 0 0 0 0} err]} {
        tk_messageBox -icon warning -message [format [fsa_text renumber_failed] $err]
        fsa_log [format [fsa_text renumber_failed] $err]
        return
    }
    set ::fsa(renumber_done) 1
    fsa_update_summary
    fsa_set_message [fsa_text renumber_done_msg]
    fsa_log [fsa_text renumber_done_msg]
}

proc fsa_create_temp_node {} {
    global fsa_state
    set idx $::fsa(index)
    if {$fsa_state(status,$idx) eq "done"} {
        fsa_set_message [fsa_text already_done]
        return
    }
    if {$fsa_state(temp_node,$idx) ne ""} {
        fsa_set_message [format [fsa_text temp_created] $fsa_state(temp_node,$idx)]
        return
    }
    fsa_prepare_components
    set point [fsa_current_point]
    set x [dict get $point x]
    set y [dict get $point y]
    set z [dict get $point z]
    set before_nodes [fsa_all_entities nodes]
    if {[catch {*createnode $x $y $z 0 0 0} err]} {
        tk_messageBox -icon error -message [format [fsa_text create_node_failed] [dict get $point point_key] $err]
        return
    }
    set temp_node [fsa_latest_created_node $before_nodes]
    catch {*currentcollector components "AUTO_LOAD_NODES"}
    if {[fsa_mark_node $temp_node]} {
        catch {*movemark nodes 1 "AUTO_LOAD_NODES"}
    }
    set fsa_state(temp_node,$idx) $temp_node
    set fsa_state(status,$idx) "processing"
    set fsa_state(elem_snapshot,$idx) [fsa_all_entities elems]
    fsa_locate_current_temp
    fsa_refresh_task_ui
    fsa_set_message [format [fsa_text temp_created] $temp_node]
    fsa_log [format [fsa_text temp_created] $temp_node]
}

proc fsa_locate_current_temp {} {
    global fsa_state
    set idx $::fsa(index)
    set point [fsa_current_point]
    set temp_node $fsa_state(temp_node,$idx)
    fsa_show_node $temp_node $point
}

proc fsa_open_rbe2_panel {} {
    global fsa_state
    set idx $::fsa(index)
    if {$fsa_state(temp_node,$idx) eq ""} {
        fsa_set_message [fsa_text need_temp]
        return
    }
    set fsa_state(elem_snapshot,$idx) [fsa_all_entities elems]
    catch {*currentcollector components "AUTO_LOAD_RBE2"}
    fsa_locate_current_temp
    set panel_opened 0
    foreach panel_name {"rigids" "rigid" "rigidlink" "rbe2"} {
        if {[catch {hm_pushpanel $panel_name} err] == 0} {
            set panel_opened 1
            break
        } else {
            fsa_log "hm_pushpanel $panel_name failed: $err"
        }
    }
    if {!$panel_opened} {
        fsa_log "RBE2 native panel was not opened by hm_pushpanel candidates."
        fsa_set_message [fsa_text rbe2_panel_failed]
    } else {
        fsa_set_message [fsa_text rbe2_panel_opened]
    }
}

proc fsa_nodes_for_elem {eid master_node} {
    set nodes {}
    if {[catch {hm_getvalue elems id=$eid dataname=nodes} nodes]} {
        catch {set nodes [hm_getentityvalue elems $eid nodes 0]}
    }
    set result {}
    foreach node $nodes {
        if {$node ne $master_node} {
            lappend result $node
        }
    }
    return $result
}

proc fsa_complete_current {} {
    global fsa_state
    set idx $::fsa(index)
    set point [fsa_current_point]
    if {$fsa_state(status,$idx) eq "done"} {
        fsa_set_message [fsa_text already_done]
        return
    }
    set temp_node $fsa_state(temp_node,$idx)
    if {$temp_node eq ""} {
        fsa_set_message [fsa_text need_temp]
        return
    }
    set new_elems [fsa_list_diff [fsa_all_entities elems] $fsa_state(elem_snapshot,$idx)]
    if {[llength $new_elems] == 0} {
        set answer [tk_messageBox -type yesno -icon question -message [fsa_text no_new_rbe2]]
        if {$answer ne "yes"} {
            return
        }
    }
    set connected {}
    foreach eid $new_elems {
        foreach node [fsa_nodes_for_elem $eid $temp_node] {
            lappend connected $node
        }
    }
    set connected [lsort -unique $connected]
    set target [dict get $point target_node_id]
    if {$temp_node ne "AUTO"} {
        if {[catch {fsa_renumber_node $temp_node $target} err]} {
            tk_messageBox -icon error -message [format [fsa_text renumber_failed] $err]
            return
        }
    }
    set fsa_state(status,$idx) "done"
    set fsa_state(load_node,$idx) $target
    set fsa_state(rbe2_id,$idx) [join $new_elems " "]
    set fsa_state(connected,$idx) [join $connected " "]
    fsa_save_mapping_silent
    set done_msg [format [fsa_text complete_msg] [dict get $point point_key] $target]
    fsa_set_message $done_msg
    fsa_log $done_msg
    if {$idx < [expr {[llength $::fsa(points)] - 1}]} {
        incr ::fsa(index)
    } else {
        fsa_set_message [fsa_text all_complete]
    }
    fsa_refresh_task_ui
}

proc fsa_delete_temp_node {} {
    global fsa_state
    set idx $::fsa(index)
    set temp_node $fsa_state(temp_node,$idx)
    if {$temp_node eq "" || $fsa_state(status,$idx) eq "done"} {
        fsa_set_message [fsa_text no_temp_delete]
        return
    }
    if {$temp_node ne "AUTO"} {
        catch {*createmark nodes 1 $temp_node}
        catch {*deletemark nodes 1}
    }
    set fsa_state(temp_node,$idx) ""
    set fsa_state(status,$idx) "pending"
    set fsa_state(elem_snapshot,$idx) {}
    fsa_refresh_task_ui
    fsa_set_message [fsa_text temp_deleted]
    fsa_log [fsa_text temp_deleted]
}

proc fsa_can_navigate {} {
    if {[fsa_current_is_locked]} {
        fsa_set_message [fsa_text must_complete]
        return 0
    }
    return 1
}

proc fsa_prev_point {} {
    if {![fsa_can_navigate]} {
        return
    }
    if {$::fsa(index) <= 0} {
        fsa_set_message [fsa_text first_point]
        return
    }
    incr ::fsa(index) -1
    fsa_refresh_task_ui
}

proc fsa_next_point {} {
    global fsa_state
    if {$fsa_state(status,$::fsa(index)) ne "done"} {
        fsa_set_message [fsa_text must_complete]
        return
    }
    if {$::fsa(index) >= [expr {[llength $::fsa(points)] - 1}]} {
        fsa_set_message [fsa_text last_point]
        return
    }
    incr ::fsa(index)
    fsa_refresh_task_ui
}

proc fsa_save_mapping_silent {} {
    global fsa_state
    set fp [open $::fsa(mapping_csv) w]
    fconfigure $fp -encoding utf-8
    if {$::fsa(case_aware)} {
        puts $fp "\ufeffcase_index,case_name,point_key,name_cn,name_en,load_node_id,rbe2_id,connected_node_ids,status"
    } else {
        puts $fp "\ufeffpoint_key,name_cn,name_en,load_node_id,rbe2_id,connected_node_ids,status"
    }
    set count [llength $::fsa(points)]
    for {set i 0} {$i < $count} {incr i} {
        if {![info exists fsa_state(status,$i)] || $fsa_state(status,$i) ne "done"} {
            continue
        }
        set point [fsa_point_by_index $i]
        if {$::fsa(case_aware)} {
            set fields [list \
                [dict get $point case_index] \
                [dict get $point case_name] \
                [dict get $point point_key] \
                [dict get $point name_cn] \
                [dict get $point name_en] \
                $fsa_state(load_node,$i) \
                $fsa_state(rbe2_id,$i) \
                $fsa_state(connected,$i) \
                "OK"]
        } else {
            set fields [list \
                [dict get $point point_key] \
                [dict get $point name_cn] \
                [dict get $point name_en] \
                $fsa_state(load_node,$i) \
                $fsa_state(rbe2_id,$i) \
                $fsa_state(connected,$i) \
                "OK"]
        }
        set escaped {}
        foreach field $fields {
            lappend escaped [fsa_csv_escape $field]
        }
        puts $fp [join $escaped ","]
    }
    close $fp
}

proc fsa_save_mapping {} {
    fsa_save_mapping_silent
    fsa_set_message [format [fsa_text mapping_saved] $::fsa(mapping_csv)]
    fsa_log [fsa_text mapping_saved_short]
}

proc fsa_refresh_task_ui {} {
    global fsa_state
    set idx $::fsa(index)
    set point [fsa_current_point]
    set temp $fsa_state(temp_node,$idx)
    if {$temp eq ""} {
        set temp "-"
    }
    set status [fsa_status_text $fsa_state(status,$idx)]
    set case_index [dict get $point case_index]
    set case_name [dict get $point case_name]
    if {$case_index eq ""} {
        set case_index "-"
    }
    if {$case_name eq ""} {
        set case_name ""
    }
    set ::fsa(status_text) [format "%s / %s" [expr {$idx + 1}] [llength $::fsa(points)]]
    set ::fsa(point_text) [format [fsa_text point_info] \
        $case_index \
        $case_name \
        [dict get $point point_key] \
        [dict get $point name_cn] \
        [dict get $point name_en] \
        [dict get $point target_node_id] \
        $temp \
        $status \
        [dict get $point x] \
        [dict get $point y] \
        [dict get $point z]]
    fsa_locate_current_temp
}

proc fsa_clear_window {} {
    if {![winfo exists .fsa]} {
        toplevel .fsa
        wm title .fsa [fsa_text app_title]
        catch {wm attributes .fsa -topmost 1}
        catch {wm resizable .fsa 1 1}
        return
    }
    foreach child [winfo children .fsa] {
        destroy $child
    }
    catch {wm attributes .fsa -topmost 1}
    catch {raise .fsa}
}

proc fsa_build_setup_ui {} {
    fsa_clear_window
    fsa_update_summary
    catch {wm geometry .fsa 540x380}
    catch {wm minsize .fsa 460 320}
    frame .fsa.root -padx 10 -pady 10
    pack .fsa.root -fill both -expand 1
    frame .fsa.root.header
    label .fsa.root.header.title -text [fsa_text setup_title] -font $::fsa(ui_font_bold) -anchor w
    frame .fsa.root.info -relief groove -bd 1 -padx 8 -pady 8
    label .fsa.root.info.caption -text [fsa_text setup_section] -font $::fsa(ui_font_bold) -anchor w
    label .fsa.root.info.summary -textvariable ::fsa(summary_text) -justify left -anchor w -font $::fsa(ui_font)
    frame .fsa.root.actions -relief groove -bd 1 -padx 8 -pady 8
    label .fsa.root.actions.caption -text [fsa_text action_section] -font $::fsa(ui_font_bold) -anchor w
    label .fsa.root.actions.hint -text [fsa_text renumber_hint] -justify left -anchor w -font $::fsa(ui_font)
    frame .fsa.root.actions.buttons
    button .fsa.root.actions.buttons.renumber -text [fsa_text renumber_btn] -command fsa_renumber_existing_nodes -font $::fsa(ui_font)
    button .fsa.root.actions.buttons.refresh -text [fsa_text refresh_btn] -command fsa_update_summary -font $::fsa(ui_font)
    button .fsa.root.actions.buttons.reload -text [fsa_text reload_btn] -command fsa_reload_points -font $::fsa(ui_font)
    button .fsa.root.actions.buttons.start -text [fsa_text start_btn] -command fsa_build_task_ui -font $::fsa(ui_font_bold)
    label .fsa.root.message -textvariable ::fsa(message_text) -anchor w -relief sunken -bd 1 -font $::fsa(ui_font)
    grid .fsa.root.actions.buttons.renumber -row 0 -column 0 -sticky ew -padx 4 -pady 4
    grid .fsa.root.actions.buttons.refresh -row 0 -column 1 -sticky ew -padx 4 -pady 4
    grid .fsa.root.actions.buttons.reload -row 1 -column 0 -sticky ew -padx 4 -pady 4
    grid .fsa.root.actions.buttons.start -row 1 -column 1 -sticky ew -padx 4 -pady 4
    grid columnconfigure .fsa.root.actions.buttons 0 -weight 1
    grid columnconfigure .fsa.root.actions.buttons 1 -weight 1
    pack .fsa.root.header.title -side left -fill x -expand 1
    pack .fsa.root.info.caption -fill x
    pack .fsa.root.info.summary -fill both -expand 1 -pady 4
    pack .fsa.root.actions.caption -fill x
    pack .fsa.root.actions.hint -fill x -pady 4
    pack .fsa.root.actions.buttons -fill x
    pack .fsa.root.header -fill x -pady 4
    pack .fsa.root.info -fill both -expand 1 -pady 6
    pack .fsa.root.actions -fill x -pady 6
    pack .fsa.root.message -fill x -pady 4
}

proc fsa_build_task_ui {} {
    fsa_clear_window
    catch {wm geometry .fsa 500x430}
    catch {wm minsize .fsa 430 360}
    frame .fsa.root -padx 10 -pady 10
    pack .fsa.root -fill both -expand 1
    frame .fsa.root.header
    label .fsa.root.header.title -text [fsa_text task_title] -font $::fsa(ui_font_bold) -anchor w
    label .fsa.root.header.status -textvariable ::fsa(status_text) -font $::fsa(ui_font_bold) -anchor e
    frame .fsa.root.info -relief groove -bd 1 -padx 8 -pady 8
    label .fsa.root.info.caption -text [fsa_text info_section] -font $::fsa(ui_font_bold) -anchor w
    label .fsa.root.info.point -textvariable ::fsa(point_text) -justify left -anchor w -font $::fsa(ui_font)
    frame .fsa.root.actions -relief groove -bd 1 -padx 8 -pady 8
    label .fsa.root.actions.caption -text [fsa_text action_section] -font $::fsa(ui_font_bold) -anchor w
    frame .fsa.root.actions.buttons
    button .fsa.root.actions.buttons.prev -text [fsa_text prev_btn] -command fsa_prev_point -font $::fsa(ui_font)
    button .fsa.root.actions.buttons.next -text [fsa_text next_btn] -command fsa_next_point -font $::fsa(ui_font)
    button .fsa.root.actions.buttons.create -text [fsa_text create_temp_btn] -command fsa_create_temp_node -font $::fsa(ui_font)
    button .fsa.root.actions.buttons.rbe2 -text [fsa_text open_rbe2_btn] -command fsa_open_rbe2_panel -font $::fsa(ui_font)
    button .fsa.root.actions.buttons.complete -text [fsa_text complete_btn] -command fsa_complete_current -font $::fsa(ui_font_bold)
    button .fsa.root.actions.buttons.delete -text [fsa_text delete_temp_btn] -command fsa_delete_temp_node -font $::fsa(ui_font)
    button .fsa.root.actions.buttons.save -text [fsa_text save_mapping_btn] -command fsa_save_mapping -font $::fsa(ui_font)
    button .fsa.root.actions.buttons.exit -text [fsa_text exit_btn] -command {fsa_save_mapping_silent; destroy .fsa} -font $::fsa(ui_font)
    label .fsa.root.message -textvariable ::fsa(message_text) -anchor w -relief sunken -bd 1 -font $::fsa(ui_font)
    grid .fsa.root.actions.buttons.prev -row 0 -column 0 -sticky ew -padx 4 -pady 4
    grid .fsa.root.actions.buttons.next -row 0 -column 1 -sticky ew -padx 4 -pady 4
    grid .fsa.root.actions.buttons.create -row 1 -column 0 -sticky ew -padx 4 -pady 4
    grid .fsa.root.actions.buttons.rbe2 -row 1 -column 1 -sticky ew -padx 4 -pady 4
    grid .fsa.root.actions.buttons.complete -row 2 -column 0 -sticky ew -padx 4 -pady 4
    grid .fsa.root.actions.buttons.delete -row 2 -column 1 -sticky ew -padx 4 -pady 4
    grid .fsa.root.actions.buttons.save -row 3 -column 0 -sticky ew -padx 4 -pady 4
    grid .fsa.root.actions.buttons.exit -row 3 -column 1 -sticky ew -padx 4 -pady 4
    grid columnconfigure .fsa.root.actions.buttons 0 -weight 1
    grid columnconfigure .fsa.root.actions.buttons 1 -weight 1
    pack .fsa.root.header.title -side left -fill x -expand 1
    pack .fsa.root.header.status -side right
    pack .fsa.root.info.caption -fill x
    pack .fsa.root.info.point -fill both -expand 1 -pady 4
    pack .fsa.root.actions.caption -fill x
    pack .fsa.root.actions.buttons -fill x
    pack .fsa.root.header -fill x -pady 4
    pack .fsa.root.info -fill both -expand 1 -pady 6
    pack .fsa.root.actions -fill x -pady 6
    pack .fsa.root.message -fill x -pady 4
    fsa_refresh_task_ui
}

set ::fsa(points) [fsa_read_points $::fsa(load_points_csv)]
if {[llength $::fsa(points)] == 0} {
    error [format [fsa_text input_csv_not_found] $::fsa(load_points_csv)]
}
fsa_state_init
fsa_prepare_components
fsa_build_setup_ui
fsa_log [format [fsa_text initialized] [llength $::fsa(points)]]
