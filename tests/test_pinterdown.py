import pytest
from pinterdown.resolver import extract_pin_id
from pinterdown.downloader import sanitize_filename

def test_extract_pin_id():
    url1 = "https://www.pinterest.com/pin/123456789012345678/"
    assert extract_pin_id(url1) == "123456789012345678"

    url2 = "https://pinterest.com/pin/987654321/"
    assert extract_pin_id(url2) == "987654321"

    url3 = "https://example.com/other/path"
    assert extract_pin_id(url3) == "unknown"

def test_sanitize_filename():
    assert sanitize_filename("Meu Pin Legal! #1") == "Meu_Pin_Legal_1"
    assert sanitize_filename("   ") == "pin_download"
    assert sanitize_filename("test/file:name*?<>|") == "testfilename"
