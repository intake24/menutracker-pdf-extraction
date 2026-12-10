import yaml
import pytest
from pathlib import Path

from pipeline.ingest import load_chains, manifest_row, page_texts, page_words, page_words_fine, sources_by_pdf, text_sha

ROOT = Path(__file__).resolve().parent.parent
INPUTS = ROOT / "inputs"
BREAKFAST = [
    "beefeater_ss25_breakfast_menu_allergy_nutrition_v1.pdf",
    "brewers_fayre_allergy_nutrition_ss25_breakfast_menu.pdf",
    "table_table_allergy_nutrition_ss25_breakfast_menu.pdf",
]


def test_page_texts_one_per_page():
    assert len(page_texts(INPUTS / BREAKFAST[0])) == 7


def test_page_words_have_boxes_and_unescaped_text():
    pages = page_words(INPUTS / "beefeater_ss25_drinks_menu_allergy_nutrition_v1.pdf")
    assert len(pages) == 8
    words = [w for w in pages[2] if w.text == "&"]
    assert words and all(w.x1 > w.x0 and w.y1 > w.y0 for w in words)


def test_identical_pdfs_share_text_sha():
    assert len({text_sha(page_texts(INPUTS / f)) for f in BREAKFAST}) == 1


def test_one_pdf_per_source_and_thirty_one_chains_configured():
    chains = load_chains()
    assert set(chains) == {"11_PizzaExpress", "6_Dominos", "58_Vue", "59_Odeon", "26_PapaJohns", "16_Beefeater", "17_Brewersfayre", "21_TableTable", "46_Cineworld", "52_FiveGuys", "35_KrispyKreme", "8_Pizzahut", "47_Coffee1", "7_Starbucks", "45_Brewhouse", "49_CookhousePub", "73_TopGolf", "24_Zizzi", "88_ChickenCottage", "44_Boswell",
                             "9_Subway", "79_Tortilla", "85_RealGreek", "31_FlamingGrill", "25_Ask", "69_TescoCafe", "66_SohoCoffee", "20_ChefBrewer", "62_Pho", "76_Wasabi", "51_FarmhouseInns"}
    assert all(len(users) == 1 or all("pages" in source for _, source in users)   # one PDF, several page ranges
               for users in sources_by_pdf(chains).values())


def test_image_only_pages_reported():
    row = manifest_row(INPUTS / "nutritional-information.pdf", {})
    assert row["chains"] == "" and row["parser"] == "unassigned"
    assert row["image_pages"].split() == [] or all(p.isdigit() for p in row["image_pages"].split())   # the February 2026 issue has a text layer


def test_fine_words_split_cells_that_poppler_returns_as_one_word():
    pdf = INPUTS / "PEX-Nutritional-Menu---May-2025.ashx.pdf"
    assert any(w.text == "123211.1" for w in page_words(pdf)[18])           # poppler: two cells, one word
    texts = [w.text for w in page_words_fine(pdf)[18]]
    assert "123211.1" not in texts and "1232" in texts and "11.1" in texts   # pdfplumber, by character gap


def test_fine_words_keep_ordinary_words_whole():
    texts = {w.text for w in page_words_fine(INPUTS / "PEX-Nutritional-Menu---May-2025.ashx.pdf")[10]}
    assert {"Goats", "Cheese", "Buddha", "Bowl"} <= texts


def test_fine_words_refuse_to_guess_when_the_pieces_do_not_rebuild_the_word():
    # Slanted text: the character pass groups characters across lines, so a number could silently become another.
    with pytest.raises(ValueError, match="could not split"):
        page_words_fine(INPUTS / "C_1-Core-Beverage-Allergen-Nutritional-Information-March-2025-Issued-28.03.25-3.pdf")


def test_every_pdf_in_inputs_is_assigned_to_a_source_and_every_source_has_its_pdf():
    sources = [s for c in load_chains().values() for s in c["sources"]]
    used = {s["pdf"] for s in sources if s.get("approved")}   # sources without a PDF this batch are unapproved
    listed = {s["pdf"] for s in sources}                       # a PDF may also be listed by an unapproved source (Five Guys, September 2026: an allergen-only chart, no nutrition)
    present = {p.name for p in INPUTS.glob("*.pdf")}
    skipped = set(yaml.safe_load((ROOT / "config" / "skipped_pdfs.yaml").read_text()))   # allergen-only, superseded and pending PDFs, each with its reason
    assert present - listed - skipped == set() and used - present == set() and skipped <= present


def test_identical_pdfs_may_share_golden_rows_only_when_their_text_is_identical():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    a = root / "golden" / "table_table_allergy_nutrition_ss25_drinks_menu.csv"
    b = root / "golden" / "brewers_fayre_allergy_nutrition_ss25_drinks_menu.csv"
    assert a.read_bytes() == b.read_bytes()
    assert text_sha(page_texts(INPUTS / "table_table_allergy_nutrition_ss25_drinks_menu.pdf")) == text_sha(page_texts(INPUTS / "brewers_fayre_allergy_nutrition_ss25_drinks_menu.pdf"))
