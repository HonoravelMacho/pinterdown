import pytest
from pinterdown.resolver import extract_pin_id
from pinterdown.downloader import sanitize_filename
from pinterdown.extractor import is_valid_media_url

def test_extract_pin_id():
    assert extract_pin_id("https://www.pinterest.com/pin/123456789012345678/") == "123456789012345678"
    assert extract_pin_id("https://pinterest.com/pin/987654321/") == "987654321"
    assert extract_pin_id("https://example.com/other/path") == "unknown"

def test_sanitize_filename():
    assert sanitize_filename("Meu Pin Legal! #1") == "Meu_Pin_Legal_1"
    assert sanitize_filename("   ") == "pin_download"
    assert sanitize_filename("test/file:name*?<>|") == "testfilename"

def test_is_valid_media_url():
    # Valid pinimg originals or mp4
    assert is_valid_media_url("https://i.pinimg.com/originals/73/25/03/7325039e42811436aa8c68451f1887f6.jpg") is True
    assert is_valid_media_url("https://v1.pinimg.com/videos/123/mp4/720p/video.mp4") is True
    
    # Invalid placeholders, avatars, icons
    assert is_valid_media_url("https://i.pinimg.com/140x140_RS/avatar.jpg") is False
    assert is_valid_media_url("https://s.pinimg.com/images/user_placeholder.png") is False
    assert is_valid_media_url("https://i.pinimg.com/originals/badge_icon.png") is False
    assert is_valid_media_url("") is False
    assert is_valid_media_url(None) is False
