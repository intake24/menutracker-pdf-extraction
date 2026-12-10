# Findings report, December 2026 batch (two PDFs)

Date: 2026-12-10. Scope: the two PDFs in `inputs/`. Result: two CSVs, 569 rows, no model calls.

## Outputs

| File | Chain | PDF | Rows | Errors | Warnings | Golden rows |
|---|---|---|---|---|---|---|
| `outputs/51_FarmhouseInns.csv` | Farmhouse Inns (new chain) | `farmhouse_nutritional_information.pdf` (40 pages) | 468 | 0 | 19 | 9 |
| `outputs/52_FiveGuys.csv` | Five Guys | `FGUK_FOH_allergen_ingredient_nutrition_MM_shake_DIGITAL_20261013.pdf` (1 page) | 101 | 7 rows (10 flags) | 9 rows | 6 |

Both CSVs hold nutrition only (no allergen columns), values as printed. Files in `outputs/data-dictionary/`: `findings-report-2026-12.md` (this file), `_llm_usage.md`, `_flags.csv`, `_verification.csv`.

## Checks

- Rows against the text layer: Farmhouse 468 rows = 468 table lines (322 Main + 15 Breakfast + 73 Kids + 58 No Gluten Containing, counted from the Menu cell text); every page has its 15 rows (last pages 7, 14, 14, 13).
- `figcheck.py`: every figure of every row is on its page (Farmhouse 3,744 figures; Five Guys 1,809), 0 misses.
- Golden rows read against the page: `golden/farmhouse_nutritional_information.csv` (9 rows) and `golden/FGUK_FOH_..._20261013.csv` (6 rows); `gcheck.py` bad 0; the Kids page 30 rows were also checked by eye on the rendered page; `eval` 0 failures for both.
- Full test suite: 337 passed (re-run after the last config change below). `tests/test_ingest.py::test_every_pdf_in_inputs_is_assigned_to_a_source_and_every_source_has_its_pdf` fails because `inputs/` now holds only the December PDFs while the November sources are still approved in `config/chains.yaml` (state of the folder, not a code fault; it passed with the November inputs).

## Findings

1. **The November decision to skip the Five Guys PDF was wrong.** The November check read the top of the page (the allergen guide). The page is 2000 x 12030 pt and stacks the allergen guide, the ingredients (from y 3361) and the nutrition guide (from y 7633). The nutrition guide has the same 9 + 9 figure layout as the March and September PDFs. The skip entry is removed from `config/skipped_pdfs.yaml`.
2. **Farmhouse Inns is a new chain** (`51_FarmhouseInns`): one PDF with four menus (AW26 Core Menu, Breakfast, Kids, Core Menu NGC = No Gluten Containing Main). The allergen PDF of Farmhouse Inns and Greene King stays skipped; `57_GreeneKing` has no nutrition PDF.
3. **The "% Reference Intake" cells are not kept.** Each of the 8 nutrients has a Per Serving figure and an RI cell. The RI cell is printed as a percentage for energy and salt but as a decimal (`0.3`, `0.0`) for fat, carbohydrate and sugar, and as `N.A` on the Kids menu. They are read into columns named `-` and dropped (owner default, not yet confirmed).
4. **`menu_section` carries the menu.** The Menu cell and the Menu Cat. cell are joined as printed: `Farmhouse Inns - AW26 Core Menu - Starters`. Without the menu, the same dish in Main and No Gluten Containing could not be told apart, and five rows were flagged "duplicate with different values" until the menu was added.
5. **Dish names are kept as printed**, including "- Please select your choices from the following:" (46 rows). The choices are the rows printed under that dish ("Chips", "Mashed Potato"); the link to the dish above is not encoded. Kids page 31 has a heading row "Pick & Mix Choices" across the table; it is skipped (`skip_lines`), and the rows under it keep their own printed Menu Cat. (a first version made it a parent title, which leaked onto later rows; the reviewer found it).
6. **193 Farmhouse rows are exact duplicates** (same name and the same values as another row), for example sauces repeated under several dishes and dishes common to Main and No Gluten Containing. They are kept: each is printed in the PDF.
7. **Flags are the PDFs' own inconsistencies**, none a parser fault (every figure is on the page):
   - Farmhouse: 19 Atwater warnings (Texan BBQ Sauce 216 kcal stated, 173 estimated; Cloudy Apple Juice 300 kcal; Baby Food Tomato & Mozzarella Pasta Shapes 98 kcal with protein 40.3 g, which is printed).
   - Five Guys: 7 rows with errors (kJ/kcal mismatch: Green Peppers, Diced Green Peppers, Lettuce, HP Brown Sauce; sugars above carbohydrates: M&Ms; saturates above fat: Relish) and 9 rows with Atwater warnings (Little Bacon Burger 537 kcal stated, 1,826 estimated).

## Parser changes (all opt-in, tests first, in `pipeline/parsers/numeric_table.py`)

| Option | What it does | Used by |
|---|---|---|
| `min_y` | drops words above a y (a number or a `{page: y}` map) | Five Guys (7700) |
| `skip_lines` with `re:` | a pattern entry drops a line (the page footer with its number) | Farmhouse |
| `percent_cells` | a cell `14%` is read as `14`; name its column `-` | Farmhouse |
| `category_column` | glues the two-line Menu and Menu Cat. cells onto the nearest line of figures | Farmhouse |
| `skip_words` with `re:` | pattern entry (added, then not needed; kept with a test) | none |

Other config: `column_gap: 30` for Five Guys (centred cells on a 2000 pt page), `wrap_lines` and `wrap_below_lines: 2.5` for Farmhouse (four-line names centred on their figures), `text_values: ['N.A']` and `skip_lines: ['Pick & Mix Choices']` for the Kids menu.

## Model usage

None. Both parsers read the text layer; 0 calls, $0.00 (`_llm_usage.md`).

## Open points for the owner

1. Drop the RI columns (done by default)?
2. Keep the "Please select your choices" sentence in the dish name and the option rows as separate rows (done by default)?
3. The 193 exact duplicates stay (done by default).
4. A fresh reviewer read the parser diff: no correctness bug; its one data finding (the Pick & Mix title leaking into later Kids sections) is fixed.
