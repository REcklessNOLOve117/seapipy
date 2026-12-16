"""Fail the dedicated engine job if its selected cases did not actually run."""

from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def main():
    root = ET.parse(Path(sys.argv[1])).getroot()
    cases = root.findall('.//testcase')
    if not cases:
        raise SystemExit('No engine test cases were reported')
    if any(case.find(tag) is not None for case in cases for tag in ('skipped', 'failure', 'error')):
        raise SystemExit('Engine test cases must all execute and pass')
    print(f'Verified {len(cases)} executed engine cases, zero skips/failures/errors')


if __name__ == '__main__':
    main()
