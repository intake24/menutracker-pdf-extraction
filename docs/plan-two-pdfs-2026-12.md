# Plan: two PDFs to extract in `inputs/` (written 2026-12-10)

`inputs/` holds two PDFs. Both were skipped in the November batch as "allergen only". Both do hold nutrition figures, so the November skip was wrong for them. Checked on 2026-12-10 with `pdftotext`, `pdfplumber` and rendered pages. No model call was made.

## What is in the folder

| File | Chain | Size | What it holds |
|---|---|---|---|
| `FGUK_FOH_allergen_ingredient_nutrition_MM_shake_DIGITAL_20261013.pdf` | `52_FiveGuys` | 1 page, 2000 x 12030 pt | One very tall page with three stacked sections: allergen guide (top), ingredients (about y 3361), **nutrition guide (from y 7633 to the bottom)**. The November check read only the top of the page and called it an allergen chart. |
| `farmhouse_nutritional_information.pdf` | `51_FarmhouseInns` (new chain, not in `config/chains.yaml`) | 40 pages, A4 landscape, text layer | Four combined menus, "Per Serving" figures with a "% Reference Intake" column after each nutrient. |

Farmhouse pages (data tables only; the others are a key page or a "Page 2" footer page):

| Menu | Pages with a table | Rows per page |
|---|---|---|
| Main (AW26) | 3-24 (24 has 7) | 15 |
| Breakfast | 27 | 15 |
| Kids | 30-34 (31 and 34 have 14) | 15 |
| No Gluten Containing Main (NGC) | 37-40 (40 has 13) | 15 |

About 460 rows in total. Row counts are from a `pdftotext` count of lines with a figure and a "%"; they are estimates until the coverage check runs.

## Plan A: Five Guys (`52_FiveGuys`)

Same layout as the old source (`FGUK_..._Myprotein_shake_DIGITAL_20260805.pdf`, pages 5-6): nine figures per serving, then nine per 100 g, kJ first. The old source can be reused.

1. Rename the pdf in the `52_FiveGuys` source. Remove `pages: ['5-6']`.
2. **Code gap:** `numeric_table` has no option to read only the part of a page below a given y. The allergen and ingredient sections above y 7633 must not be parsed. Test first: add an opt-in option (for example `min_y: 7633`) with a test that fails before the change. A fresh reviewer for the parser change.
3. Check the rotated document code in the right margin (`max_x`: the page is 2000 pt wide now, the old value 580 does not apply; re-measure).
4. `skip_lines` and `wrap_lines` for the Lettuce Wrap: check whether the row still exists; keep only what the page needs.
5. `run --chain 52_FiveGuys`; compare the row count with the text-layer line count; `flags`; `figcheck.py` against the PDF (every figure must be on the page).
6. Golden rows (4-6): first and last row, a `Cheese (pasteurised)` row with a bracket, a row with a `*`, `Diced Jalapeno Peppers`. `gcheck.py`, then by eye on the rendered page.
7. Set `approved: true` only after the done criteria. `allergens: false` stays (nutrition only).
8. Remove the Five Guys entry from `config/skipped_pdfs.yaml`.

## Plan B: Farmhouse Inns (`51_FarmhouseInns`)

New chain. One identical allergen PDF (77 pages) for Farmhouse Inns and Greene King stays skipped. `57_GreeneKing` has no nutrition PDF; do not add it.

1. `manifest`, then `scaffold --chain 51_FarmhouseInns --pdf farmhouse_nutritional_information.pdf`. Confirm the chain id and name against `~/dev/menutracker/menutracker.ipynb` (section "51. Farmhouse Inns").
2. One `numeric_table` source per menu (four sources, one `pages` list each) so that `menu` and category can differ: Main, Breakfast, Kids, NGC. Put the menu name in the row's menu column if the pipeline has one; the table's own columns are "Menu", "Menu Cat." and "Dish Name".
3. Columns, left to right: kJ, % RI, kcal, % RI, fat, % RI, saturates, % RI, carbohydrates, % RI, sugars, % RI, protein, % RI, salt, % RI. The "% Reference Intake" columns are not nutrition values: decide with the owner whether to drop them (my default: drop them, since earlier chains with RI columns did not keep them; check `config/chains.yaml` for how the existing chains name them).
4. Things the parser must handle (check each in a trial run, add an option with a test first if it stops):
   - The header is a stack of nine lines with rotated-free but multi-line labels; use `header: Energy` or the equivalent.
   - "Menu" and "Menu Cat." are text columns before the dish name ("Farmhouse Inns - AW26 Core Menu" wraps on two lines in the Menu cell).
   - Dish names wrap on two or three lines and some read "Please select your choices from the following:" with the choices as the next rows ("Chips", "Mashed Potato"). These are options of the dish above: the owner's rule is values as printed, so keep each row as printed and keep the sentence in the name; do not merge or invent.
   - The same dish may appear in Main and NGC with different values: the export dedupe flags only the same name, size and region with different values. Give each menu its own `menu_section` or category so the rows stay apart, and check the flag list.
5. Run, then `coverage` (rows against lines with figures per page), `flags`, `figcheck.py` over every page.
6. Golden rows (3-9 per menu, 12-20 in total): first and last row of each menu, a dish with options, a two-line name.
7. `eval`, `report`.
8. Remove the "skip" note for `51_FarmhouseInns` in the goal file; keep the allergen PDF skipped.

## Order of work

1. Intake: `manifest`, update the intake table in `docs/goal-batch-2026-11.md` (or a new December goal file).
2. Plan B first (no code change expected, so most of the risk is the config); Plan A second (needs the `min_y` option, test first and review).
3. For each chain: run, coverage, flags, figcheck, golden, eval, commit (no `Co-Authored-By`).
4. At the end: full test suite (`tests/test_ingest.py` counts chains and PDFs: the Farmhouse chain makes it 24 chains in the November count), `report`, the findings and end-of-round notes, the handoff doc.

## Questions for the owner

1. Drop the "% Reference Intake" columns for Farmhouse? (default: yes)
2. One CSV `outputs/51_FarmhouseInns.csv` with all four menus (default), or separate files?
3. NGC (No Gluten Containing Main) dishes repeat Main dishes in part: keep both, as printed? (default: yes, with the menu name in the row)
4. Is the page-1 skip of the Five Guys November PDF to be mentioned in the report? (default: yes, one line)

## Cost

Both PDFs have a text layer, so every parser here is text-layer and free. No model call is planned. Do not start a vision read for either.
