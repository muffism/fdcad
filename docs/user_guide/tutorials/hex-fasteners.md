# Hex fasteners

## What you will make

An ISO M6 hexagon head bolt with a hexagon nut and a plain washer below it, as three bodies. Every size comes from FDCAD's screw and washer tables: 10 mm across the flats, a 4 mm head, a 5.2 mm nut, a 12 mm washer 1.6 mm thick with a 6.4 mm hole. The threads are cosmetic, so the part stays light.

## What you will learn

- Reading standard sizes from the Hole Tool's tables (the size list of the Hole Tool shows the same values).
- Three bodies in one part with Merge result turned off.
- Cosmetic threads on a shank and in a nut.

## Steps

1. Choose File, **New Part** (Ctrl+N) and pick millimetres. Open Tools, **Equations** and add `Flats = 10mm`, `HeadHeight = 4mm`, `NutHeight = 5.2mm`, `WasherOD = 12mm` and `WasherThickness = 1.6mm`.
2. Sketch on Front Plane. Click **Polygon** and untick **Corners on the circle**, so the circle's diameter is the size across the flats. Click the origin, then a point straight above it. Dimension the inner circle to `=Flats`, click the top side and add **Horizontal**. Exit and rename it to `Head Sketch`.
3. Click **Extruded Boss** (Shift+E), Blind, depth `=HeadHeight`. Rename it to `Head`.
4. Sketch on the head's top face: a circle 6 mm across on the centre. Extrude it 20 mm. Rename it to `Shank`.
5. Select Front Plane in the tree, click **Plane**, set Distance to -15 and click OK. Rename it to `Nut Plane`. Sketch on it: a polygon `=Flats` across at the origin, made as in step 2. Extrude it `=NutHeight` with **Merge result** off. Rename it to `Nut`.
6. Sketch on `Nut Plane` again: a circle 5 mm across (the M6 tap drill) at the origin. Make it an **Extruded Cut**, Blind `=NutHeight` into the nut (the arrow in the preview points into it). Rename it to `Nut Hole`.
7. Add another plane from Front Plane with Distance -25 and name it `Washer Plane`. Sketch on it a circle `=WasherOD` across and a circle 6.4 mm across, both at the origin. Extrude it `=WasherThickness` with **Merge result** off. Rename it to `Washer`.
8. Click the arrow under **Hole Tool** and choose **Cosmetic Thread**. Pick the round edge at the free end of the shank: Size M6 (diameter 6, pitch 1), Blind, 16 mm long. Rename it to `Bolt Thread`.
9. Add a second cosmetic thread on the front edge of the nut's hole, 5.2 mm long. Set Size to M6, because the 5 mm hole alone reads as M5. Rename it to `Nut Thread`.

## Check your result

1. Choose File, **Open Sample**, Hex fasteners.
2. It has three bodies with a total volume of about 1389.6 mm³.

## Try this

- Change the sizes to M8: Flats 13, HeadHeight 5.3, NutHeight 6.8, an 8 mm shank, a 6.8 mm tap drill, threads of size M8, a 16 mm washer 1.6 mm thick with an 8.4 mm hole.
- Replace the cosmetic threads with **Thread** (under Hole Tool) and a 0.1 mm Print Fit clearance to print them, as in the nut and bolt tutorial.
