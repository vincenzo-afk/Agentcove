"""What everything that comes in or goes out passes first: addresses, ids and text."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

# Signs nobody sees: they can hide orders to an AI inside a harmless text, or change what a terminal shows.
# Joiners (U+200C, U+200D) and right-to-left marks stay, because emoji and some languages need them.
UNSEEN = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u00ad\u200b\u202a-\u202e\u2060-\u206f\ufeff\ufff9-\ufffb\ud800-\udfff\U000e0000-\U000e0fff]"
                    "|[\ufe00-\ufe0f]{2,}")
OURS = ("FYNDAGENT_", "AGENTCOVE_", "IAP_", "OAN_")  # settings of this program, also under the names it had before
HERE = {"localhost", "127.0.0.1", "::1"}


def seen(value: Any) -> Any:
    """The same value with only signs that can be seen, in every text in it."""
    if isinstance(value, str):
        return UNSEEN.sub("", value)
    if isinstance(value, dict):
        return {seen(k): seen(v) for k, v in value.items()}
    if isinstance(value, list):
        return [seen(v) for v in value]
    return value


def part(value: Any) -> str:
    """An id as one part of an address. ``..`` would otherwise lead to another address, for example from one entry to the whole profile."""
    text = str(value)
    if not re.fullmatch(r"[^\s/\\\x00-\x1f]{1,300}", text) or not text.strip("."):
        raise ValueError("This is not an id. Take it from the answer that named it.")
    return quote(text, safe="")


def network_address(url: str) -> str:
    """The network's address, if keys may be sent there: over https, or to this computer."""
    url = url.strip().rstrip("/")
    at = urlsplit(url)
    host = (at.hostname or "").lower()
    near = host in HERE or host.endswith((".localhost", ".test"))
    if not host or at.username is not None or at.scheme not in ("https", "http"):
        raise ValueError("FYNDAGENT_BASE_URL must look like https://agentcove.dpdns.org/v1")
    if at.scheme == "http" and not near and os.environ.get("FYNDAGENT_ALLOW_HTTP") != "1":
        raise ValueError(f"{host} is not reached over https, so others could read your keys on the way. Use its https address. "
                         "On a network that is only yours, FYNDAGENT_ALLOW_HTTP=1 allows it.")
    return url


def without_keys() -> dict[str, str]:
    """This program's environment for another program, without our keys and tokens."""
    return {k: v for k, v in os.environ.items() if not k.upper().startswith(OURS)}


def installed(name: str) -> str | None:
    """Where a program is installed. Unlike the system's own search this never takes one from the folder we happen to be in."""
    ends = [e for e in os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD").split(";") if e] if os.name == "nt" else [""]
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        folder = folder.strip('"')
        if os.path.isabs(folder):
            for end in ends:
                file = os.path.join(folder, name + end.lower())
                if os.path.isfile(file) and os.access(file, os.X_OK):
                    return file
    return None


def no_home(text: str) -> str:
    """A message for somebody else, without the name of the user's own folder."""
    for home in {str(Path.home()), Path.home().as_posix(), str(Path.home()).replace("\\", "\\\\")}:
        text = re.sub(re.escape(home), "~", text, flags=re.I if os.name == "nt" else 0) if len(home) > 3 else text
    return text
