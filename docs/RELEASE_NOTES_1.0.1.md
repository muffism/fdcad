# FDCAD 1.0.1 release notes

Release date: 2026-12-26.

FDCAD 1.0.1 fixes 87 faults found by using version 1.0.0 to build everyday parts. Parts saved by 1.0.0 open as before and keep their shape.

## Download

1. Windows: run `FDCAD-1.0.1-windows-x64-setup.exe`. It installs over 1.0.0 and keeps your settings. FDCAD has no paid developer certificate, so SmartScreen can show "Windows protected your PC": choose More info, then Run anyway.
2. Windows without installing: download `FDCAD-portable.exe` and double click it. It keeps its settings in a folder named `FDCAD Data` beside it.
3. Mac (Apple Silicon): open `FDCAD-1.0.1-macos-arm64.dmg` and drag FDCAD into Applications. If macOS blocks the first start, go to System Settings, then Privacy & Security, scroll down to FDCAD and click Open Anyway.

## The fixes you will notice most

1. Undo and Redo work while a feature panel is open: Ctrl+Z takes back the last value, choice or pick in it.
2. Roof takes a second or two on an outline with circles, and gives smooth cones in one body. It took minutes and left loose chips. An outline with a hole gets the right shape.
3. Hole Tool: a click on a face places the first hole at once.
4. Sketches: a changed dimension no longer changes the size of arcs and slots that it is not about, and a distance to a line or a part edge keeps its side.
5. Threads pick the right size for the hole they are put on, in metric or inch to match the part.
6. An Extruded Cut from a sketch on a plane starts into the part, not away from it.
7. Feature panels open faster, most of all on large parts, and long work in Roof, Living Hinge and Delete Face no longer freezes the window.
8. Escape, Enter and Delete work right after a panel closes, and shortcuts that did nothing now work.
9. Six more commands have icons of their own, and fifteen icons that were hard to tell apart are redrawn.
10. The bracket, plate and turned shaft tutorials can be followed as written.

The [change log](https://github.com/muffism/fdcad/blob/v1.0.1/CHANGELOG.md) has the full list.

## Good to know

1. A roof saved by 1.0.0 keeps its shape. When that shape is wrong, the roof shows a warning with the button Build the Roof Right. Until you use it, an old roof with round holes can still take minutes to rebuild.
2. A fillet that is far too large can still make the window wait for a while.
3. The Mac build is checked by the automated build only. Please report anything that looks wrong on a Mac.
