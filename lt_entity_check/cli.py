import os
import sys
from typing import List, Optional, Tuple

USAGE = "usage: lt-entity-check <path>\n"
HELP = (USAGE + "\nRead one saved 9-digit legal entity code from a file.\n"
        "The last digit must be the modulus-11 remainder of weights 1 through 8.\n"
        "Remainder 10 is not a digit.\n")


def resolve_args(args: List[str]) -> Tuple[str, Optional[str]]:
    if len(args) != 1:
        return "usage", None
    if args[0] in ("-h", "--help"):
        return "help", None
    if args[0].startswith("-") and args[0] != "-":
        return "usage", None
    return "path", args[0]


def read_limited(path: str) -> Tuple[Optional[bytes], Optional[str]]:
    try:
        fd = os.open(path, os.O_RDONLY)
        try:
            data = os.read(fd, 65)
        finally:
            os.close(fd)
    except OSError:
        return None, "unreadable"
    if len(data) > 64:
        return None, "too-large"
    return data, None


def validate(data: bytes) -> Tuple[Optional[str], Optional[str]]:
    if len(data) > 64:
        return None, "too-large"
    if data.endswith(b"\n"):
        data = data[:-1]
    if any(byte < 48 or byte > 57 for byte in data):
        return None, "bad-char"
    if len(data) != 9:
        return None, "bad-length"
    total = sum((byte - 48) * weight for weight, byte in enumerate(data[:8], 1))
    if total % 11 != data[8] - 48:
        return None, "bad-check"
    return data.decode("ascii"), None


def main(args: Optional[List[str]] = None) -> int:
    kind, path = resolve_args(sys.argv[1:] if args is None else args)
    if kind == "help":
        sys.stdout.write(HELP)
        return 0
    if kind == "usage":
        sys.stderr.write(USAGE)
        return 2
    data, error = read_limited(path)
    if error is None:
        code, error = validate(data)
    if error is not None:
        sys.stdout.write("error " + error + "\n")
        return 1
    sys.stdout.write("lt-entity-check " + code + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
