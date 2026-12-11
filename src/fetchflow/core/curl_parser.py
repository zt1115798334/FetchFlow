from __future__ import annotations

import re
import shlex
from pathlib import Path
from urllib.parse import unquote, urlparse

from fetchflow.core.models import DownloadTask


def _safe_filename(value: str) -> str:
    name = unquote(value).replace("\\", "/").split("/")[-1]
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    return name or "download"


def _split_command(command: str) -> list[str]:
    # curl snippets copied from terminals sometimes contain line-continuation marks.
    normalized = command.replace("\\\r\n", " ").replace("\\\n", " ")
    normalized = normalized.replace("^\r\n", " ").replace("^\n", " ")
    return shlex.split(normalized, posix=True)


def parse_curl_command(command: str, directory: str) -> DownloadTask:
    command = command.strip()
    if not command:
        raise ValueError("curl 命令不能为空")

    args = _split_command(command)
    if args and Path(args[0]).name.lower() in {"curl", "curl.exe"}:
        args = args[1:]

    url: str | None = None
    output: str | None = None
    headers: dict[str, str] = {}
    i = 0

    while i < len(args):
        arg = args[i]

        if arg in {"--url", "-o", "--output", "-A", "--user-agent",
                   "-H", "--header", "-e", "--referer", "-b", "--cookie"}:
            if i + 1 >= len(args):
                raise ValueError(f"参数 {arg} 缺少值")
            value = args[i + 1]
            if arg == "--url":
                url = value
            elif arg in {"-o", "--output"}:
                output = value
            elif arg in {"-A", "--user-agent"}:
                headers["User-Agent"] = value
            elif arg in {"-H", "--header"}:
                if ":" not in value:
                    raise ValueError(f"无法识别请求头：{value}")
                key, val = value.split(":", 1)
                headers[key.strip()] = val.strip()
            elif arg in {"-e", "--referer"}:
                headers["Referer"] = value
            elif arg in {"-b", "--cookie"}:
                headers["Cookie"] = value
            i += 2
            continue

        if arg.startswith("--url="):
            url = arg.split("=", 1)[1]
        elif arg.startswith("--output="):
            output = arg.split("=", 1)[1]
        elif arg.startswith("--user-agent="):
            headers["User-Agent"] = arg.split("=", 1)[1]
        elif arg.startswith("--header="):
            value = arg.split("=", 1)[1]
            if ":" in value:
                key, val = value.split(":", 1)
                headers[key.strip()] = val.strip()
        elif arg.startswith("-o") and len(arg) > 2:
            output = arg[2:]
        elif arg.startswith("http://") or arg.startswith("https://"):
            url = arg
        # -L, -C -, --compressed and other transport flags need no translation:
        # requests follows redirects by default; resume is handled by the engine.
        i += 1

    if not url:
        raise ValueError("没有找到有效的 HTTP/HTTPS URL")

    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("仅支持 HTTP/HTTPS 下载链接")

    if not output:
        output = Path(unquote(parsed.path)).name or "download"

    return DownloadTask(
        url=url,
        filename=_safe_filename(output),
        directory=str(Path(directory).expanduser().resolve()),
        headers=headers,
    )


def parse_curl_text(text: str, directory: str) -> list[DownloadTask]:
    """Parse pasted commands; each line beginning with curl starts a new task."""
    commands: list[str] = []
    current: list[str] = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.upper() == "END":
            break
        # Allow END appended to the last command, e.g. ... -A "agent"END
        line = re.sub(r"\bEND\s*$", "", line, flags=re.IGNORECASE).strip()
        if not line:
            continue
        if re.match(r"^curl(?:\.exe)?\b", line, flags=re.IGNORECASE):
            if current:
                commands.append(" ".join(current))
            current = [line]
        elif current:
            current.append(line)

    if current:
        commands.append(" ".join(current))

    tasks: list[DownloadTask] = []
    errors: list[str] = []
    for number, command in enumerate(commands, start=1):
        try:
            tasks.append(parse_curl_command(command, directory))
        except (ValueError, OSError) as exc:
            errors.append(f"第 {number} 条命令：{exc}")

    if not tasks and errors:
        raise ValueError("\n".join(errors))
    return tasks
