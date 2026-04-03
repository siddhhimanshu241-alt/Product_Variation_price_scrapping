from product_scraper.extract.price import parse_price_text


def test_parse_price_text_inr() -> None:
    assert parse_price_text("₹7,999.00") == 7999.0


def test_parse_price_text_usd() -> None:
    assert parse_price_text("$49.99") == 49.99


def test_parse_price_text_none() -> None:
    assert parse_price_text("") is None
