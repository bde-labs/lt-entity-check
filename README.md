Check one saved 9-digit Lithuanian legal entity code and report whether the last digit is the modulus-11 remainder.

[![Checks](https://github.com/bde-labs/lt-entity-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/lt-entity-check/actions/workflows/checks.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/)
[![Zero dependencies](https://img.shields.io/badge/dependencies-zero-green.svg)](https://github.com/bde-labs/lt-entity-check)
[![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/bde-labs/lt-entity-check)

## Quickstart

```bash
uvx --from git+https://github.com/bde-labs/lt-entity-check lt-entity-check samples/clean.txt
```

```bash
pipx install git+https://github.com/bde-labs/lt-entity-check
lt-entity-check samples/clean.txt
```

```bash
python3 -B -m lt_entity_check samples/clean.txt
```

## Example

```text
$ lt-entity-check samples/clean.txt
lt-entity-check 123456786
```

`samples/clean.txt` is the nine digits `123456786` plus one trailing line feed. The first eight digits times the weights 1, 2, 3, 4, 5, 6, 7, and 8 are 1, 4, 9, 16, 25, 36, 49, and 64. The sum is 204. `204 = 18 × 11 + 6`, so the last digit is 6.

## What it checks

The file holds one code. One trailing line feed is allowed and is not part of the code. Every other byte must be an ASCII digit, and there must be nine of them. The last digit must equal the remainder when the weighted sum of the first eight digits is divided by 11. The weights, from the left, are 1, 2, 3, 4, 5, 6, 7, and 8. Remainder 0 is the digit 0, including when the sum is 0. Remainder 10 is not a digit: every last digit fails, and this tool does not choose another body.

The rule is the non-natural-person part of section II of the OECD Lithuania TIN sheet: https://www.oecd.org/tax/automatic-exchange/crs-implementation-and-assistance/tax-identification-numbers/Lithuania-TIN.pdf. That sheet prints no legal-entity example. The numbers here are arithmetic from the published weight row.

## Scope and non-goals

The tool does not contact a register and does not use the network. It does not accept an 11-digit personal code. It does not apply a second weight row. It does not treat `11` minus the remainder as the digit. A space, a hyphen, or a letter is rejected.

## Contributing

Issues, fixtures, and pull requests are welcome. Keep the program on the Python standard library, and keep it able to run with its own directory as the repository root.
