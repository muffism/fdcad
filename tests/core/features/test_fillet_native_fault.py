"""A kernel fault inside a fillet becomes a fillet error, not a closed app (D2899).

Found by a fillet and chamfer sweep over the samples: on print_in_place_hinge, a fillet
on edge(f11/cap/end|f13/side/e3) of 2.5 mm or 4 mm, just past the 2.44 mm the faces
allow, made the kernel read freed memory and closed the process, while 3 mm and 6 mm
failed with a message. With the kernel's fault handling on, its fillet algorithm catches
the fault like any other failure. The build runs in a child process, so a regression
fails this test instead of ending the test run. Windows only: elsewhere the kernel does
not turn faults into exceptions and the crash guard (D1035) still applies.
"""

from __future__ import annotations

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]

SCRIPT = textwrap.dedent(
    """
    import sys
    import threading

    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer

    from fdcad.core.document.model import Feature, Param
    from fdcad.core.features.base import FeatureState
    from fdcad.core.io.fdef import load
    from fdcad.core.naming.select import reference_for
    from fdcad.core.rebuild.engine import RebuildEngine

    doc = load(sys.argv[1])
    engine = RebuildEngine()
    report = engine.rebuild(doc)
    body = next(
        report.results[f.id].body
        for f in reversed(doc.features)
        if report.results[f.id].body is not None
    )
    ex = TopExp_Explorer(body.shape, TopAbs_EDGE)
    ref = None
    while ex.More() and ref is None:
        found = reference_for(body, ex.Current())
        if found is not None and found.get("name") == "edge(f11/cap/end|f13/side/e3)":
            ref = found
        ex.Next()
    assert ref is not None, "the hinge edge is gone"
    for radius in (2.5, 4.0):
        fid = doc.new_feature_id()
        doc.features.append(
            Feature(
                fid,
                "fillet",
                f"Fillet {fid}",
                params={"fillet_type": "constant", "radius": Param(str(radius), radius)},
                refs={"edges": [ref]},
            )
        )
        out = {}
        # The app rebuilds on a worker thread, where the kernel sets fault handling apart.
        worker = threading.Thread(target=lambda: out.update(rep=engine.rebuild(doc)))
        worker.start()
        worker.join()
        res = out["rep"].results[fid]
        assert res.state is FeatureState.ERROR, res.state
        print("ERROR:", " ".join(i.message for i in res.issues))
        doc.features.pop()
    """
)


@pytest.mark.skipif(sys.platform != "win32", reason="the kernel converts faults on Windows")
def test_a_fillet_just_past_the_limit_is_an_error_not_a_crash() -> None:
    sample = ROOT / "samples" / "print_in_place_hinge.fdprt"
    done = subprocess.run(
        [sys.executable, "-c", SCRIPT, str(sample)],
        capture_output=True,
        text=True,
        timeout=300,
        cwd=ROOT,
        check=False,
    )
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    errors = [line for line in done.stdout.splitlines() if line.startswith("ERROR:")]
    assert len(errors) == 2
    for line in errors:
        assert "largest radius" in line and "Reduce the radius" in line
