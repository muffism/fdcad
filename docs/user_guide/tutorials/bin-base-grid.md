# Bin base grid

## What you will make

The base plate the storage bins sit on: 3 by 2 cells of 42 mm, each a 3 mm deep pocket 1.2 mm in from the cell's sides. The cells are 39.6 mm square. A bin from [storage-bin.md](storage-bin.md) made a little smaller than that drops into a cell and stays put (see Try this).

## What you will learn

- Formulas that place shapes on a grid, such as `=Grid * 2 + Lip`.
- One sketch with several closed shapes cut in one Extruded Cut.

## Steps

1. Choose File, **New Part** (Ctrl+N) and pick millimetres. In **Equations** add `Grid = 42mm`, `Lip = 1.2mm` and `Base = 5mm`.
2. Sketch on Front Plane: a rectangle from the origin, `=Grid * 3` by `=Grid * 2`. Extrude it `=Base`. Rename it to `Base`.
3. Sketch on the large front face, the one that faces you: six rectangles `=Grid - 2 * Lip` square, in three columns and two rows. Dimension the left side of each from the left edge of the part: `=Lip` in the first column, `=Grid + Lip` in the second and `=Grid * 2 + Lip` in the third. Dimension the bottom side of each from the bottom edge: `=Lip` in the first row and `=Grid + Lip` in the second. Rename it to `Cell Sketch`.
4. Click **Extruded Cut**, Blind, 3 mm into the plate. Rename it to `Cells`.

## Check your result

1. Choose File, **Open Sample**, Bin base grid.
2. The volume is 24693.12 mm³.

## Try this

- Set `Grid` to `40mm`: the plate and every cell follow.
- Make a bin for one cell: in the storage bin, set `Grid` to `39.2mm`, `Wide` to `1` and `Deep` to `1`. That leaves a gap of 0.2 mm on each side.
- Set `Lip` to `1mm` for a looser fit of the bins: each cell grows to 40 mm.
