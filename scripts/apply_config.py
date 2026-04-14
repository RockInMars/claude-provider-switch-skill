from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from scripts.common import ConfigSwitchError, apply_selection, dump_json


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--project-dir', default='.')
    parser.add_argument('--profile')
    parser.add_argument('--plugin-group')
    args = parser.parse_args()

    try:
        result = apply_selection(
            project_dir=Path(args.project_dir),
            requested_profile=args.profile,
            requested_plugin_group=args.plugin_group,
        )
    except ConfigSwitchError as error:
        print(str(error), file=sys.stderr)
        return 1

    print(dump_json(result), end='')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
