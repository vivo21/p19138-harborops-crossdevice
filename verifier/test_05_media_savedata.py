from __future__ import annotations

import io
import urllib.request

from PIL import Image

from verifier.helpers import collect_tags, no_browser_errors, srcset_widths


def find_hero_image(html: str) -> dict[str, str | None]:
    images = [
        tag
        for tag in collect_tags(html, "img")
        if "data-hero-image" in tag
    ]
    assert len(images) == 1
    return images[0]


def test_e_normal_picture_variants_are_valid_files(seeded_live, client):
    response = client.get("/")
    assert response.status_code == 200
    html = response.content.decode()
    assert 'data-data-mode="full"' in html
    assert "save-data" in response["Vary"].lower()
    assert "已启用省流模式" not in html

    sources = [
        tag
        for tag in collect_tags(html, "source")
        if (tag.get("type") or "").lower() == "image/webp"
    ]
    assert sources, "missing WebP source"
    webp_widths: dict[int, str] = {}
    for source in sources:
        webp_widths.update(srcset_widths(source.get("srcset") or ""))
    assert set(webp_widths) == {240, 480, 960}
    assert all(url.split("?")[0].endswith(".webp") for url in webp_widths.values())

    image = find_hero_image(html)
    jpeg_widths = srcset_widths(image.get("srcset") or "")
    assert set(jpeg_widths) == {240, 480, 960}
    assert all(url.split("?")[0].endswith(".jpg") for url in jpeg_widths.values())
    assert image.get("width") == "960"
    assert image.get("height") == "360"
    assert image.get("decoding") == "async"
    assert image.get("sizes")
    assert image.get("alt")
    assert image.get("src", "").split("?")[0].endswith("berth-hero-480.jpg")

    unique_urls = {
        **{f"webp-{width}": url for width, url in webp_widths.items()},
        **{f"jpg-{width}": url for width, url in jpeg_widths.items()},
    }
    assert len(unique_urls) == 6
    for width_label, url in unique_urls.items():
        expected_width = int(width_label.split("-")[1])
        with urllib.request.urlopen(seeded_live.url + url, timeout=20) as remote:
            assert remote.status == 200, url
            body = remote.read()
            content_type = remote.headers.get("Content-Type", "")
        if width_label.startswith("webp"):
            assert content_type.startswith("image/webp"), (url, content_type)
        else:
            assert content_type.startswith("image/jpeg"), (url, content_type)
        with Image.open(io.BytesIO(body)) as opened:
            assert opened.width == expected_width, (url, opened.size)
            assert opened.height == expected_width * 3 // 8, (url, opened.size)


def test_e_save_data_lite_mode_is_server_rendered(seeded_live, client):
    response = client.get("/", HTTP_SAVE_DATA="on")
    assert response.status_code == 200
    html = response.content.decode()
    assert 'data-data-mode="lite"' in html
    assert "已启用省流模式" in html
    assert "save-data" in response["Vary"].lower()
    assert len(
        [
            tag
            for tag in collect_tags(html, "source")
            if (tag.get("type") or "").lower() == "image/webp"
        ]
    ) == 0
    image = find_hero_image(html)
    assert image.get("src", "").split("?")[0].endswith("berth-hero-240.jpg")
    assert not image.get("srcset")


def test_e_browser_uses_webp_variant_in_normal_mode(seeded_live, open_page):
    opened = open_page(seeded_live, "phone")
    page = opened["page"]
    no_browser_errors(opened)
    page.wait_for_function(
        "() => { const image = document.querySelector('[data-hero-image]'); "
        "return image && image.complete && image.naturalWidth > 0; }"
    )
    image = page.locator("[data-hero-image]").evaluate(
        "(element) => ({currentSrc: element.currentSrc, naturalWidth: element.naturalWidth})"
    )
    assert ".webp" in image["currentSrc"]
    assert image["naturalWidth"] > 0
    assert page.locator("html").get_attribute("data-data-mode") == "full"
    assert page.locator("[data-hero-picture] source").count() == 1


def test_e_browser_save_data_page_uses_240_jpeg(seeded_live, open_page):
    opened = open_page(
        seeded_live,
        "phone",
        headers={"Save-Data": "on"},
    )
    page = opened["page"]
    no_browser_errors(opened)
    assert page.locator("html").get_attribute("data-data-mode") == "lite"
    assert page.get_by_text("已启用省流模式").is_visible()
    assert page.locator("[data-hero-picture] source").count() == 0
    image = page.locator("[data-hero-image]")
    assert image.get_attribute("src").endswith("berth-hero-240.jpg")
    assert image.get_attribute("srcset") is None
    page.wait_for_function(
        "() => { const image = document.querySelector('[data-hero-image]'); "
        "return image && image.complete && image.naturalWidth > 0; }"
    )
    assert image.evaluate("(element) => element.currentSrc").endswith(
        "berth-hero-240.jpg"
    )
    assert image.evaluate("(element) => element.naturalWidth") == 240
