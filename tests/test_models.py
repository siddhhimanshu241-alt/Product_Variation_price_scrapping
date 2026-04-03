from product_scraper.models import ScrapeMeta, ScrapeResult, VariationRow


def test_scrape_result_roundtrip() -> None:
    r = ScrapeResult(
        product_name="P",
        variations=[
            VariationRow(
                combination={"color": "Red"},
                price=10.0,
                availability="In Stock",
            )
        ],
        meta=ScrapeMeta(source_url="https://x/dp/B012345678", execution_seconds=1.2),
    )
    d = r.model_dump(mode="json")
    assert d["product_name"] == "P"
    assert d["variations"][0]["price"] == 10.0
    assert d["meta"]["capped"] is False
