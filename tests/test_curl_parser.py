from pathlib import Path

from fetchflow.core.curl_parser import parse_curl_command, parse_curl_text


def test_parse_common_curl_options(tmp_path: Path):
    command = (
        'curl.exe -L -C - "https://example.com/files/a%20b.zip" '
        '-o "a b.zip" -A "FetchFlow Test" '
        '-H "X-Test: yes" -e "https://example.com/" -b "sid=abc"'
    )
    task = parse_curl_command(command, str(tmp_path))

    assert task.url == "https://example.com/files/a%20b.zip"
    assert task.filename == "a b.zip"
    assert task.headers["User-Agent"] == "FetchFlow Test"
    assert task.headers["X-Test"] == "yes"
    assert task.headers["Referer"] == "https://example.com/"
    assert task.headers["Cookie"] == "sid=abc"


def test_parse_multiple_commands_and_end(tmp_path: Path):
    content = (
        'curl.exe -L "https://example.com/a.zip" -o "a.zip"\n'
        'curl "https://example.com/b.zip" -o "b.zip"END'
    )
    tasks = parse_curl_text(content, str(tmp_path))

    assert [task.filename for task in tasks] == ["a.zip", "b.zip"]


def test_reject_invalid_scheme(tmp_path: Path):
    try:
        parse_curl_command('curl "ftp://example.com/file"', str(tmp_path))
    except ValueError as exc:
        assert "HTTP/HTTPS" in str(exc)
    else:
        raise AssertionError("Expected invalid URL scheme to be rejected")
