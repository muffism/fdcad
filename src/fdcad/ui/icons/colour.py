"""Colourful icon families and SVG tints (D2907). Loaded only on first use."""

from __future__ import annotations

import xml.etree.ElementTree as ET


def _names(group: str, names: str) -> set[str]:
    return {f"{group}.{name}" for name in names.split()}


# List the actual tools. For example a point curve is reference geometry,
# while deforming at a point changes the body.
FAMILIES = {
    "add": _names("corner", "ok")
    | _names(
        "feature",
        """
        base_flange base_pad cable_tie combine corner_ears crush_ribs dome
        edge_flange extend_wall extrude gusset hinge hose_fitting insert_part
        landing_pad lattice_fill linked_copy loft miter_flange modeled_thread
        mounting_boss pipe primitive revolve rib roof sheet_tab snap_hook sprue_tree
        sweep twist_lock wrap
        """,
    )
    | _names("graph", "add_node")
    | _names(
        "relation",
        """
        coincident collinear concentric coradial equal equal_angle equal_distance
        fixed horizontal intersection length_difference length_ratio merge midpoint
        offset on_segment parallel perpendicular symmetric tangent vertical
        """,
    )
    | _names("tools", "insert_library"),
    "cut": _names(
        "feature",
        """
        break_corner corner_relief delete_body delete_face drain_holes extruded_cut
        hole lightening_pockets lofted_cut oring_groove perforation polygon_holes
        revolved_cut ring_groove rip section_cut shaft_shape sheet_corner_relief
        snap_groove swept_cut vent
        """,
    )
    | _names("sketch", "cut_away trim"),
    "modify": _names("context", "edit hide show")
    | _names("corner", "cancel")
    | _names(
        "edit",
        """
        appearance continue_rebuild copy copy_appearance delete discard_paused
        edit_by_rule force_rebuild paste paste_appearance pause_rebuilds rebuild
        rebuild_stay redo repeat undo
        """,
    )
    | _names(
        "feature",
        """
        bend bend_table chamfer circular_pattern closed_corner convert_sheet
        cosmetic_thread cross_break curve_array deform_curve deform_point draft
        edge_profile edit_bends face_relation face_seats fill_pattern fillet
        finger_joint flat_marks flatten flow fold form_tool gauge_table half_lap hem
        indent inlay insert_bends interlock intersect jog joint_helper knurl
        linear_pattern lip_groove living_hinge mark merge_faces mirror mould_cavity
        move_copy_body move_face offset_body offset_face pattern_chain point_pattern
        scale sheet_metal sheet_rules shell sketch_pattern sketched_bend split
        split_for_print stamp stone_setting stretch surface_push tab_slot
        table_pattern taper transform_handles twist unfold
        """,
    )
    | _names("filter", "body dimension point segment sketch")
    | _names("graph", "delete")
    | _names(
        "select",
        """
        all edge face filter_bar filter_edges filter_faces filter_vertices
        filters_toggle in_volume invert lasso only_bodies only_edges only_faces
        other paint previous save_set sets similar sketch to_bodies to_edges
        to_faces vertex
        """,
    )
    | _names("sketch", "repair_sketch")
    | _names(
        "tree",
        """
        body collapse_all delete_below_bar error_mark flat folder link material part
        purge_unused remove_history roll_back roll_end roll_forward roll_previous
        rollback solid_bodies warning_mark
        """,
    ),
    "reference": _names(
        "feature",
        """
        bounding_box composite_curve coord_system helix point_curve projected_curve
        ref_axis ref_plane ref_point transition_spiral
        """,
    )
    | _names("field", "axis")
    | _names("filter", "axis plane")
    | _names("graph", "comment copy editor fit group paste set_position ungroup")
    | _names("select", "plane")
    | _names("sketch", "edit_plane")
    | _names("tree", "graph graph_body origin plane")
    | _names(
        "view",
        """
        all_dimensions back before_after bottom curvature_combs dimetric
        display_quality display_states fit front hidden_lines hidden_lines_visible
        hide_reference hide_show home iso isolate left mirror_image normal_to
        orientation perspective previous redraw reset_views right save_view section
        selector set_view_as shaded shaded_edges show_all_bodies show_hovered
        show_origins show_planes show_sketches sketch_relations split_four split_one
        split_side split_stacked standard_views temporary_axes top transparency
        trimetric visibility wireframe zoom_area zoom_in zoom_out zoom_selection
        """,
    ),
    "inspect": _names(
        "evaluate",
        """
        build_volume cavities change_test compare_bodies cups_islands
        curvature_colors curvature_graph draft_analysis edge_angles geometry_check
        interference layer_fit layer_preview manufacturing mass_properties measure
        model_health overhang print_estimate repair_references undercut
        wall_thickness zebra
        """,
    )
    | _names("feature", "bend_list sensor")
    | _names("help", "tool")
    | _names(
        "helper",
        """
        around coplanar coplanar_connected inner_loops loops same_axis
        same_direction tangent
        """,
    )
    | _names(
        "print",
        """
        arrange bed_chamfer clear_fit clear_orientation coating fit_calibration
        fix_overhangs height_changes keep_fit lay_flat open_slicer scale_to_fit
        suggest_orientation
        """,
    )
    | _names("sketch", "check_sketch")
    | _names(
        "tools",
        """
        bodies_by_size configurations design_table equations expected_values
        goal_seek hole_table material named_items part_notes properties slice stats
        """,
    )
    | _names("tree", "find")
    | _names("view", "describe_part"),
    "draw": _names("context", "edit_sketch")
    | _names("corner", "exit_sketch")
    | _names("feature", "contour sketch3d")
    | _names("field", "angle depth expression regions sketch value")
    | _names("ribbon", "step_next step_previous")
    | _names(
        "sketch",
        """
        baseline_dimension blend_curve center_arc center_rectangle centerline
        chamfer circle circular_pattern close_to_model conic construction convert
        copy_entities corner_rectangle dimension discard dynamic_mirror ellipse
        equation_curve exit extend fillet fit_spline fully_define hide_construction
        hyperbola infinite_line insert_spline_point intersection_curves jog_line
        line line_arc linear_pattern midpoint_line mirror move_entities offset
        ordinate_dimension parabola parallelogram partial_ellipse perimeter_circle
        picture point polygon relations rotate_entities scale_entities select
        show_construction silhouette simplify_spline sketch slot snap_options spline
        split stretch_entities tangent_arc tangent_circle text three_point_arc
        three_point_center_rectangle three_point_corner_rectangle turned_outline
        two_point_circle
        """,
    )
    | _names("tree", "sketch")
    | _names(
        "ui",
        """
        close_tab context_menu dock_panel float_panel fullscreen info_mark pin
        pin_on preferences question_mark reverse_direction shortcut_bar toggle_left
        toggle_toolbars
        """,
    ),
    "file": _names("feature", "import_mesh import_step")
    | _names(
        "file",
        """
        batch_export close close_all export_bodies export_configs export_dxf
        export_flat export_section export_svg mirror_part new open open_view_only
        revert save save_all save_as save_copy save_copy_open save_image
        save_increment save_template
        """,
    )
    | _names("print", "save_fit")
    | _names("sketch", "insert_dxf insert_svg")
    | _names("tools", "bodies_to_files"),
}
FAMILY = {name: family for family, names in FAMILIES.items() for name in names}

# Outline, top, lit side and shaded side. Each pair is light then dark.
RAMPS = {
    "sky": (
        ("#0B3F8C", "#CFE6FF", "#5FAEFF", "#1F78E0"),
        ("#CFE6FF", "#B5DAFF", "#4DA3FF", "#1C66CC"),
    ),
    "gold": (
        ("#7A4300", "#FFF0A8", "#FFC629", "#F09A00"),
        ("#FFE9A0", "#FFE683", "#FFC21F", "#D98600"),
    ),
    "green": (
        ("#0A6B2A", "#C2F7CB", "#33CC5C", "#0E9E3C"),
        ("#A6FFBF", "#9BF5B0", "#2FD65F", "#12913A"),
    ),
    "red": (
        ("#B3140A", "#FFD2CB", "#FF5A45", "#DB2415"),
        ("#FFB3A8", "#FFB9AE", "#FF5F4A", "#C42C1C"),
    ),
    "purple": (
        ("#5B1CB3", "#E9D4FF", "#B06BFF", "#7E33E0"),
        ("#E0C4FF", "#DDBFFF", "#AE68FF", "#7430D6"),
    ),
    "teal": (
        ("#005E63", "#B8F5F0", "#1CC7BF", "#00938F"),
        ("#9FF7F0", "#96F2EA", "#1FCFC6", "#078A85"),
    ),
    "orange": (
        ("#A83C00", "#FFDDBF", "#FF8A1F", "#E06000"),
        ("#FFD0A3", "#FFCB99", "#FF8F2B", "#CC5A05"),
    ),
    "pink": (
        ("#A3105F", "#FFD0E8", "#FF5CAB", "#D62480"),
        ("#FFBADD", "#FFB5DA", "#FF62AF", "#C42579"),
    ),
}
# Solid and active part, respectively.
INKS = {
    "add": ("gold", "green"),
    "cut": ("sky", "red"),
    "modify": ("teal", "orange"),
    "reference": ("purple", "pink"),
    "inspect": ("green", "purple"),
    "draw": ("pink", "orange"),
    "file": ("orange", "sky"),
}


def recolour(family: str, text: str, dark: bool, palette: dict[str, str]) -> str:
    """Give tinted faces opaque shading. Leave status marks in their theme colours."""
    solid, action = INKS[family]
    body = RAMPS[solid][dark]
    active = RAMPS[action][dark]
    lines = palette | {"currentColor": body[0], "#ACCENT": active[0]}
    # Keep the SVG namespace local to this document. Qt expects unprefixed tags.
    root = ET.fromstring(text)
    for node in root.iter():
        node.tag = node.tag.removeprefix("{http://www.w3.org/2000/svg}")
        for attr in ("stroke", "fill"):
            token = node.get(attr)
            if token in lines:
                colour = lines[token]
                if attr == "fill" and token in ("currentColor", "#ACCENT", "#CUT"):
                    opacity = float(node.attrib.pop("fill-opacity", "1"))
                    if opacity < 1:
                        if token == "currentColor":
                            # Top, lit side and shaded side use 3%, 8-12% and 22%.
                            colour = body[1 if opacity <= 0.05 else 2 if opacity <= 0.2 else 3]
                        else:
                            colour = RAMPS["red"][dark][2] if token == "#CUT" else active[2]
                node.set(attr, colour)
    root.set("xmlns", "http://www.w3.org/2000/svg")
    return ET.tostring(root, encoding="unicode")
