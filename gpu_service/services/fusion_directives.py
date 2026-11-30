"""The fusion directives that name a path on the GPU host (UCD-591 F1.10).

`generate_image_with_fusion` (services/diffusers_backend.py) reads research
options from the strategy string, `"<base>#k=v#..."`. Two of them name a path
on this machine, and the string comes in over HTTP (routes/diffusers_routes.py,
`fusion_strategy`):

- `capdir=<dir>` creates that directory and writes step images and JSONL
  records into it, wherever the service's user may write;
- `mu=<path>` (`push_negmu`) loads that file with torch.load.

Both were written for the night series of 2026-07 and 2026-09, run by hand on
the GPU host; no surface sends them. They are refused unless the operator
switches them on for this process with AI4ARTSED_ALLOW_FS_PATHS=1.
"""

import os
from typing import Mapping, Optional

ALLOW_FS_PATHS_ENV = "AI4ARTSED_ALLOW_FS_PATHS"
FS_PATH_DIRECTIVES = ("capdir", "mu")


def fs_paths_allowed(environ: Mapping[str, str] = os.environ) -> bool:
    """Whether the operator switched the path directives on: the value "1"."""
    return (environ.get(ALLOW_FS_PATHS_ENV) or "").strip() == "1"


def refused_fs_path_directive(fs_opts: Mapping[str, str],
                              environ: Mapping[str, str] = os.environ) -> Optional[str]:
    """The reason the directives in `fs_opts` are refused, or None."""
    named = [name for name in FS_PATH_DIRECTIVES if name in fs_opts]
    if not named or fs_paths_allowed(environ):
        return None
    return (f"{', '.join(named)} name a path on the GPU host and are off; "
            f"{ALLOW_FS_PATHS_ENV}=1 in the GPU service's environment switches them on")
