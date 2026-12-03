import sys
from .cli import main, drift_curve_main, kiro_main, haunt_main, report_main

if len(sys.argv) > 1 and sys.argv[1] == "drift-curve":
    sys.exit(drift_curve_main(sys.argv[2:]))
elif len(sys.argv) > 1 and sys.argv[1] == "kiro":
    sys.exit(kiro_main(sys.argv[2:]))
elif len(sys.argv) > 1 and sys.argv[1] == "haunt":
    sys.exit(haunt_main(sys.argv[2:]))
elif len(sys.argv) > 1 and sys.argv[1] == "report":
    sys.exit(report_main(sys.argv[2:]))
else:
    sys.exit(main())
