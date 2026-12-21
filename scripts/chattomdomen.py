"""Run one incremental local collection. The Windows task handles repetition."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engine.atelje.chat_collect import collect  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--starta", action="store_true", help="Aktivera insamling från och med nu")
    args = parser.parse_args()
    result = collect(enable=args.starta, sync=True)
    if sys.stdout:
        print(json.dumps(result))
    from engine.atelje.motion_preview import resume
    resume()
    if result["errors"]:
        sys.exit(1)
