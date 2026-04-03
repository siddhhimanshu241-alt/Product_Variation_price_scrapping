from product_scraper.url_tools import (
    is_valid_http_url,
    normalize_amazon_product_url,
)


def test_is_valid_http_url() -> None:
    assert is_valid_http_url("https://www.amazon.in/dp/B0G2C8MR7L")
    assert not is_valid_http_url("not-a-url")
    assert not is_valid_http_url("ftp://example.com/x")


def test_normalize_amazon_product_url() -> None:
    long_url = (
        "https://www.amazon.in/foo/dp/B0g2c8mr7L/bar"
        "?ref=1&th=1"
    )
    assert normalize_amazon_product_url(long_url) == (
        "https://www.amazon.in/dp/B0G2C8MR7L"
    )
