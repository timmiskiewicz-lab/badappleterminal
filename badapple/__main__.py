import sys
from pathlib import Path

# Also works when a new terminal launches this file by its absolute path.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from badapple.cli import main

raise SystemExit(main())
