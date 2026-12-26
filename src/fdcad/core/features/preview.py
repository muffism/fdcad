"""Live feature preview geometry (PHASE1_CORRECTIONS C2, WORKFLOW_SPEC W6.4).

``build_preview`` makes the solid a feature would add or remove, on its own,
from the edited feature and the last rebuild's results. It runs off the UI
thread. Errors never escape: they come back as a message.
"""

from __future__ import annotations

import contextlib
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from OCP.TopoDS import TopoDS_Shape

from fdcad.core.document.model import Document, Feature
from fdcad.core.features import REGISTRY
from fdcad.core.features.base import (
    BuildContext,
    FeatureError,
    FeatureResult,
    FeatureType,
    Fix,
    PreviewHandle,
)
from fdcad.core.features.preview_lines import LINE_FEATURES, lines_of
from fdcad.core.features.solids import compound
from fdcad.core.naming.names import NamedShape
from fdcad.core.occ import ShapeMap
from fdcad.core.units import Kind

#: What to do when a preview fails (CLAUDE.md 8.4, bug hunt B5).
PREVIEW_NEXT = "Change a value, or press OK to see the full error."


@dataclass
class PreviewGeometry:
    """What the preview shows: the feature's own solid and its drag arrows."""

    shape: TopoDS_Shape | None
    handles: list[PreviewHandle] = field(default_factory=list)
    error: str | None = None
    #: Names of picked items that fail, and the fixes offered (PLAN 5A items 4 and 5).
    failed: list[str] = field(default_factory=list)
    fixes: list[Fix] = field(default_factory=list)
    #: Values for the panel, such as a vent's open area (P4.4).
    info: dict[str, float] = field(default_factory=dict)
    #: Where value labels without a drag handle sit (T15.2, D440), or None.
    anchor: tuple[float, float, float] | None = None
    #: True when ``shape`` holds only the faces the feature makes (and, for Move Face,
    #: the held and stretched ones), drawn see-through over the unchanged part (D1032).
    replaces_part: bool = False
    #: True when ``shape`` holds only outline edges, drawn as lines over the part (D585).
    outline: bool = False
    #: Faces of ``shape`` the feature made, drawn in the preview colour (D1032).
    accent: list[TopoDS_Shape] = field(default_factory=list)
    #: Move Face: faces held still and faces that stretch, in their own colours (D798).
    held: list[TopoDS_Shape] = field(default_factory=list)
    stretched: list[TopoDS_Shape] = field(default_factory=list)
    #: Fillet and Chamfer Full: cross lines across each made face, as an edge compound (PV3).
    lines: TopoDS_Shape | None = None
    #: Edges near the anchor, as lines of points (mm): value labels keep clear of them so
    #: they do not take the click meant for an edge (D2916).
    near_edges: list[list[tuple[float, float, float]]] = field(default_factory=list)
    #: What to pick first, when the error only says that something is not picked yet, else
    #: "" (D2962).
    asks_for: str = ""
    #: What the panel warns of although the feature can be built, else "" (D3000).
    warning: str = ""
    #: The feature as it was when it asked, to tell an answer that came too late.
    asked_by: Feature | None = None
    #: False for a feature type that never shows a preview: no shape is no failure then.
    has_preview: bool = True
    #: Pattern instance markers: each copy's number and point (TR59 item 4, D2400).
    markers: list[tuple[str, tuple[float, float, float]]] = field(default_factory=list)


#: How the features word a missing pick: "Mirror 1: pick a plane in the view." or "Corner
#: Relief 1: no edges are picked. Pick edges in the view."
_REQUEST = re.compile(r"(?:no [\w ]+ (?:is|are) picked\. )?(pick .+)", re.IGNORECASE | re.DOTALL)


def pick_request(name: str, exc: FeatureError) -> str:
    """What the error of feature ``name`` asks the user to pick, or "" when something that
    is picked or typed is wrong (D2962)."""
    message = str(exc)
    if exc.fixes or exc.highlight or getattr(exc, "failed", None):
        return ""
    if not message.startswith(f"{name}: "):
        return ""
    found = _REQUEST.fullmatch(message[len(name) + 2 :])
    if found is None:
        return ""
    text = found.group(1)
    return text[0].upper() + text[1:]


def _result_view(tool: NamedShape | None) -> tuple[TopoDS_Shape | None, bool, list[TopoDS_Shape]]:
    """The shape to preview, whether it is an overlay of faces, and the accent faces.

    The shape is only the faces drawn over the part, never the whole result, so the
    view meshes nothing it does not draw (PV7, D1032).
    """
    from fdcad.core.features.modify import ResultPreview

    if isinstance(tool, ResultPreview) and tool.full is not None:
        faces = [*tool.accent, *tool.held, *tool.stretched]
        if faces:
            return compound(faces), True, list(tool.accent)
        return tool.full, True, list(tool.accent)
    return (tool.shape if tool is not None else None), False, []


#: Features that give back the whole part with copies in it. The preview shows the copies.
COPY_FEATURES = {
    "linear_pattern",
    "circular_pattern",
    "pattern_chain",
    "sketch_pattern",
    "table_pattern",
    "point_pattern",
    "fill_pattern",
    "follow_pattern",
    "mirror",
}


def copies_view(
    feature: Feature, before: NamedShape | None, result: NamedShape | None
) -> NamedShape | None:
    """Only the faces a pattern or mirror makes, laid over the part as a fillet's are
    (D1032, D2964). With the whole part in the preview colour the copies were hard to
    see. Nothing when every copy is skipped. The result itself when it has no named faces
    (copied planes and axes)."""
    from fdcad.core.features.modify import ResultPreview, new_faces

    if result is None or before is None or feature.type not in COPY_FEATURES or not result.faces:
        return result
    seen = ShapeMap()
    made = []
    for name, face in result.faces:
        if name.split("/", 1)[0] == feature.id and not seen.Contains(face):
            seen.Add(face)
            made.append(face)
    if not made:
        made = new_faces(before.shape, result)
    if not made:
        return NamedShape(compound([]), [])
    return ResultPreview(result.shape, [], full=result.shape, accent=made)


def detailed_view(before: NamedShape, after: NamedShape | None, fid: str) -> NamedShape | None:
    """The detailed preview (TR164, D1417): the result with the faces the feature adds
    tinted (accent) and the faces it changes in the second colour (stretched); when the
    feature makes new bodies, only those bodies are shown."""
    from fdcad.core.features.modify import ResultPreview, new_faces
    from fdcad.core.features.solids import compound, solids

    if after is None:
        return None
    old_names = {n for n, _f in before.faces}
    fresh = new_faces(before.shape, after)
    added: list[TopoDS_Shape] = []
    changed: list[TopoDS_Shape] = []
    for face in fresh:
        names = after.names_of(face)
        if not names or all(n not in old_names for n in names):
            added.append(face)
        else:
            changed.append(face)
    full = after.shape
    old_solids = solids(before.shape)
    new_solids = [s for s in solids(after.shape) if not any(s.IsSame(o) for o in old_solids)]
    if len(solids(after.shape)) > len(old_solids) and new_solids:
        from fdcad.core.naming.names import faces_of

        full = compound(new_solids)
        inside = faces_of(full)
        added = [f for f in added if any(f.IsSame(g) for g in inside)]
        changed = []
    preview = ResultPreview(compound(fresh), [], full=full, accent=added)
    preview.stretched = changed
    return preview


def body_before(
    doc: Document, feature: Feature, results: Mapping[str, FeatureResult]
) -> NamedShape | None:
    """The part just before ``feature`` (or at the end, for a new feature), in the order
    the rebuild builds them (linked copies last, TR154, D2417)."""
    from fdcad.core.features.linked_copy import deferred_order

    order = deferred_order(list(doc.features))
    index = next((i for i, f in enumerate(order) if f.id == feature.id), None)
    earlier = order if index is None else order[:index]
    body: NamedShape | None = None
    for f in earlier:
        result = results.get(f.id)
        if result is not None and not f.suppressed:
            body = result.body
    return body


def build_preview(
    doc: Document,
    feature: Feature,
    results: Mapping[str, FeatureResult],
    variables: dict[str, tuple[Kind, float]] | None = None,
    cancelled: Callable[[], bool] = lambda: False,
) -> PreviewGeometry:
    """Build the preview of ``feature``. Never raises."""
    ftype = REGISTRY.get(feature.type)
    if ftype is None:
        return PreviewGeometry(None, error=f"{feature.type} has no preview.")
    from fdcad.core.features.preview_anchor import near_edges, pick_anchor

    before = body_before(doc, feature, results)
    ctx = BuildContext(doc, before, dict(results), variables or {}, cancelled)
    try:
        ftype.validate(feature)
        tool = copies_view(feature, before, ftype.tool(feature, ctx))
        if feature.data.get("preview_detailed") and before is not None:  # TR164 (D1417)
            tool = detailed_view(before, ftype.execute(feature, ctx).body, feature.id) or tool
        handles = ftype.preview_handles(feature, ctx)
        info = ftype.preview_info(feature, ctx)
    except FeatureError as exc:
        partial = getattr(exc, "partial", None)
        part = partial if isinstance(partial, NamedShape) else None
        shape, replaces, accent = _result_view(part)
        failed = list(getattr(exc, "failed", None) or exc.highlight)
        anchor = pick_anchor(feature, before, part.shape if part is not None else None)
        asks_for = pick_request(feature.name, exc) if part is None else ""
        return PreviewGeometry(
            shape,
            error=str(exc),
            asks_for=asks_for,
            asked_by=feature if asks_for else None,
            failed=failed,
            fixes=list(exc.fixes),
            anchor=anchor,
            near_edges=near_edges(feature, before),
            replaces_part=replaces,
            accent=accent,
        )
    except Exception as exc:  # kernel failure: the preview just stays empty
        error = f"Preview failed ({type(exc).__name__}). {PREVIEW_NEXT}"
        return PreviewGeometry(None, error=error, anchor=pick_anchor(feature, before, None))
    shape, replaces, accent = _result_view(tool)
    anchor = pick_anchor(feature, before, tool.shape if tool is not None else None)
    from fdcad.core.features.modify import ResultPreview
    from fdcad.core.features.pattern_markers import instance_markers

    warning = ""
    with contextlib.suppress(Exception):  # what is missing or fails is said elsewhere
        warning = ftype.preview_warning(feature, ctx)
    held = list(tool.held) if isinstance(tool, ResultPreview) and replaces else []
    stretched = list(tool.stretched) if isinstance(tool, ResultPreview) and replaces else []
    lines = None
    if replaces and feature.type in LINE_FEATURES and accent:
        edges = lines_of(accent)
        lines = compound(edges) if edges else None
    return PreviewGeometry(
        shape,
        handles,
        lines=lines,
        info=info,
        warning=warning,
        anchor=anchor,
        replaces_part=replaces,
        accent=accent,
        held=held,
        stretched=stretched,
        markers=instance_markers(feature, ctx),
        near_edges=near_edges(feature, before),
        has_preview=type(ftype).tool is not FeatureType.tool,
    )
