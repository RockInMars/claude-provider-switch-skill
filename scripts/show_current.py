from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from scripts.common import dump_json, load_current_settings_summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--project-dir', default='.')
    args = parser.parse_args()

    summary = load_current_settings_summary(Path(args.project_dir))
    print(dump_json(summary), end='')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
