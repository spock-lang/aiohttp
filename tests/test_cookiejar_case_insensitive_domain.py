from __future__ import annotations

from http.cookies import SimpleCookie
from yarl import URL

from aiohttp.cookiejar import CookieJar


def test_cookiejar_uppercase_domain_from_headers_matched() -> None:
    """RFC 6265 §5.2.3: Domain attribute must be lowercased before matching/storing."""
    jar = CookieJar()
    jar.update_cookies_from_headers(
        ["sid=abc; Domain=EXAMPLE.COM; Path=/"],
        URL("http://sub.example.com/"),
    )
    cookies = jar.filter_cookies(URL("http://sub.example.com/"))
    assert "sid" in cookies
    assert cookies["sid"].value == "abc"
    assert "sid" in jar.filter_cookies(URL("http://example.com/"))


def test_cookiejar_mixed_case_domain_exact_host_and_no_response_url() -> None:
    jar = CookieJar()
    jar.update_cookies_from_headers(
        ["tok=xyz; Domain=.Example.Com; Path=/"],
        URL("http://example.com/"),
    )
    assert "tok" in jar.filter_cookies(URL("http://example.com/"))
    assert "tok" in jar.filter_cookies(URL("http://api.example.com/"))

    jar2 = CookieJar()
    c = SimpleCookie()
    c["manual"] = "1"
    c["manual"]["domain"] = "EXAMPLE.ORG"
    jar2.update_cookies(c)
    assert "manual" in jar2.filter_cookies(URL("http://example.org/"))


def test_cookiejar_clear_domain_case_insensitive() -> None:
    jar = CookieJar()
    jar.update_cookies_from_headers(
        ["a=1; Domain=example.com; Path=/"],
        URL("http://example.com/"),
    )
    assert "a" in jar.filter_cookies(URL("http://example.com/"))
    jar.clear_domain("EXAMPLE.COM")
    assert "a" not in jar.filter_cookies(URL("http://example.com/"))
