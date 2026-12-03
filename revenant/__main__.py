import sys
from .cli import main, drift_curve_main

if len(sys.argv) > 1 and sys.argv[1] == "drift-curve":
    sys.exit(drift_curve_main(sys.argv[2:]))
else:
    sys.exit(main())
