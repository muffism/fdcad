# FDCAD

FDCAD ("Fully Defined CAD") is an open source parametric part modeler for macOS (Apple Silicon) and Windows. Parts are saved as `.fdprt` files, an open JSON format (`.fdef` before v1.0), and export to STEP, STL and 3MF.

Version 1.0 has sketches with relations and dimensions, features from extrudes and revolves to sweeps, lofts, fillets, shells, holes and patterns, sheet metal, equations and configurations, direct editing, and checks for 3D printing. The node editor (Phase 7) builds geometry from a graph. See `CHANGELOG.md` for the full list and `docs/user_guide` for how to use it.

To report a problem, use Help, Diagnostics, Report a Problem in the app, or open an issue here.

## Install

Download the installer for your computer from GitHub Releases. Look for the letters FD in white and orange on a dark blue tile.

### First launch of an unsigned app

FDCAD has no paid developer certificate. The Mac app is ad hoc signed. Only continue past a warning if you trust the download.

1. **Mac (Apple Silicon)**. Open the `.dmg` and drag FDCAD to Applications. Open FDCAD from Applications. If macOS blocks it, go to System Settings, then Privacy & Security. Scroll down to FDCAD, click **Open Anyway** and confirm.
2. **Windows (x64)**. Run the file ending in `-windows-x64-setup.exe`. If SmartScreen shows "Windows protected your PC", choose **More info**, then **Run anyway**. Start FDCAD at the end of setup or from the Start menu.
3. **Windows without installing**. Download `FDCAD-portable.exe` and double click it. It keeps its settings in a folder named `FDCAD Data` beside it, and takes longer to start than an installed FDCAD. SmartScreen can show the same warning.

On first launch, click **Close Welcome**. Choose **New Part** or try **File > Open Sample > Bracket**. Use **File > Save As** to keep your own copy. **Help > Open User Guide** works offline.

## Build from source

You need [uv](https://docs.astral.sh/uv/) and Python 3.13.

```
uv sync
uv run fdcad
```

Run the tests with `uv run pytest`. See `CONTRIBUTING.md` for the full developer setup.

## License

FDCAD is free software under the GNU General Public License, version 3 or later. See `LICENSE`. Third party components and their licenses are listed in `THIRD_PARTY_NOTICES.txt`, and `SOURCE_OFFER.md` says how to get the source of the GPL and LGPL components.

FDCAD is not affiliated with or endorsed by Dassault Systèmes or Robert McNeel and Associates; SOLIDWORKS, Rhinoceros and Grasshopper are their trademarks.

Copyright (C) 2026 the FDCAD contributors.
