# Nut and bolt

## What you will make

An M8 bolt with a 13 mm hexagon head and 17 mm of thread, and its nut beside it, with a 0.1 mm printing clearance on both threads. Print both and screw the nut on to check your printer's threads.

## What you will learn

- Hexagons drawn with the Polygon tool and sized across the flats.
- Two bodies in one part: the nut is extruded with Merge result turned off.
- **Thread**, a real cut thread, with a clearance for printing.

## Steps

1. Choose File, **New Part** (Ctrl+N) and pick millimetres. Open Tools, **Equations** and add `Flats = 13mm`, `Head = 5.5mm` and `NutHeight = 6.5mm`.
2. Sketch on Front Plane. Click **Polygon** and untick **Corners on the circle**, so the circle's diameter is the size across the flats. Click the origin, then a point straight above it. Dimension the inner circle to `=Flats`, click the top side and add **Horizontal**. Exit and rename it to `Head Sketch`.
3. Click **Extruded Boss** (Shift+E), Blind, depth `=Head`. Rename it to `Head`.
4. Sketch on the head's top face: a circle 8 mm across on the centre. Extrude it 20 mm. Rename it to `Shaft`.
5. Sketch on Front Plane again: a second polygon to the right of the head, made the same way, and a circle 7.25 mm across on its centre. Dimension the centre 25 mm from the origin along X. Then click the origin, Ctrl click the centre and add **Horizontal**, so they are level. Extrude it `=NutHeight` with **Merge result** off. Rename it to `Nut`.
6. Click the arrow under **Hole Tool** and choose **Thread**. Pick the round edge at the free end of the shaft. Set Size M8 (diameter 8, pitch 1.25), Method Cut Thread and End Condition Blind, 17 mm long. Under Printing set **Print Fit** to Clearance and **Fit Tolerance** to 0.1. Rename it to `Bolt Thread`.
7. Add a second thread on the front edge of the nut's hole, 6.5 mm long, with the same size and fit. Check that Size says M8: the hole alone also suits other sizes. Rename it to `Nut Thread`.

## Check your result

1. Choose File, **Open Sample**, Nut and bolt.
2. It has two bodies with a total volume of about 2289.6 mm³.

## Try this

- Set the Fit Tolerance of both threads to `0.2` if the printed nut is tight.
- Change the **Profile** of both threads to Printable 90 Degree: the 45 degree flanks print upright without supports. The nut's 7.25 mm hole suits that form too.
