import platform
import shutil
from json import JSONDecodeError, loads
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener

import psutil

from .schemas import ModelStatus, SystemInfo


class LoopbackOnly(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        # The configured local endpoint is the only one this check may contact.
        return None


def system_info() -> SystemInfo:
    try:
        ram = round(psutil.virtual_memory().total / 1024**3, 1)
    except (OSError, RuntimeError):
        ram = None
    return SystemInfo(
        os=platform.system(), release=platform.release(),
        logical_cores=psutil.cpu_count(), memory_gib=ram,
    )


def model_status() -> ModelStatus:
    local = build_opener(ProxyHandler({}), LoopbackOnly())
    try:
        with local.open("http://127.0.0.1:11434/api/version", timeout=0.7) as response:
            data = loads(response.read(4096))
        reachable = isinstance(data, dict) and isinstance(data.get("version"), str)
    except (URLError, OSError, JSONDecodeError, UnicodeError):
        reachable = False
    return ModelStatus(installed=shutil.which("ollama") is not None, reachable=reachable)
