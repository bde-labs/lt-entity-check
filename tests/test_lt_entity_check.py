import contextlib
import hashlib
import io
import subprocess
import sys
import unittest

from lt_entity_check.cli import main, resolve_args, validate

USAGE = b'usage: lt-entity-check <path>\n'
HELP = (USAGE + b'\nRead one saved 9-digit legal entity code from a file.\n'
        b'The last digit must be the modulus-11 remainder of weights 1 through 8.\n'
        b'Remainder 10 is not a digit.\n')


def run_main(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        status = main(args)
    return status, out.getvalue().encode(), err.getvalue().encode()


def run_module(module, args, env=None):
    result = subprocess.run([sys.executable, '-B', '-m', module] + args,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    return result.returncode, result.stdout, result.stderr


class ArgTests(unittest.TestCase):
    def test_zero_args_usage(self):
        self.assertEqual(run_main([]), (2, b'', USAGE))

    def test_two_args_usage(self):
        self.assertEqual(run_main(['a', 'b']), (2, b'', USAGE))

    def test_help_short_exact(self):
        self.assertEqual(run_main(['-h']), (0, HELP, b''))

    def test_help_long_exact(self):
        self.assertEqual(run_main(['--help']), (0, HELP, b''))

    def test_help_bytes_ignore_columns(self):
        for columns in ('20', '40', '80'):
            with self.subTest(columns=columns):
                self.assertEqual(run_module('lt_entity_check', ['--help'], {'COLUMNS': columns}), (0, HELP, b''))

    def test_usage_does_not_echo_argument(self):
        result = run_main(['-bad\ninjected'])
        self.assertEqual(result, (2, b'', USAGE))
        self.assertNotIn(b'injected', result[2])

    def test_dash_dash_usage(self):
        self.assertEqual(run_main(['--']), (2, b'', USAGE))

    def test_help_with_extra_is_usage(self):
        for args in (['-h', 'path'], ['--help-me']):
            self.assertEqual(run_main(args), (2, b'', USAGE))

    def test_exact_dash_is_path_not_usage(self):
        self.assertEqual(resolve_args(['-']), ('path', '-'))
        self.assertEqual(run_main(['-']), (1, b'error unreadable\n', b''))


class ReadTests(unittest.TestCase):
    def test_missing_path_unreadable(self):
        self.assertEqual(run_main(['samples/no-such-file.txt']), (1, b'error unreadable\n', b''))

    def test_directory_unreadable(self):
        self.assertEqual(run_main(['samples']), (1, b'error unreadable\n', b''))

    def test_too_large_65(self):
        self.assertEqual(run_main(['samples/too-large.bin']), (1, b'error too-large\n', b''))

    def test_sixty_four_digits_not_too_large(self):
        self.assertEqual(validate(b'1' * 64), (None, 'bad-length'))
        self.assertEqual(run_main(['samples/sixty-four-digits.txt']), (1, b'error bad-length\n', b''))

    def test_sixty_four_letters_bad_char(self):
        self.assertEqual(run_main(['samples/sixty-four-letters.txt']), (1, b'error bad-char\n', b''))

    def test_too_large_letter_not_bad_char(self):
        self.assertEqual(run_main(['samples/too-large-letter.bin']), (1, b'error too-large\n', b''))


class ByteTests(unittest.TestCase):
    pass


def byte_test(data, verdict):
    def test(self):
        self.assertEqual(validate(data), (None, verdict))
    return test


for name, data, verdict in [
    ('empty_bad_length', b'', 'bad-length'),
    ('lone_lf_bad_length', b'\n', 'bad-length'),
    ('space_bad_char', b'12345678 ', 'bad-char'),
    ('hyphen_bad_char', b'12345678-', 'bad-char'),
    ('letter_bad_char', b'12345678A', 'bad-char'),
    ('unicode_digit_bad_char', '６'.encode(), 'bad-char'),
    ('crlf_bad_char', b'123456786\r\n', 'bad-char'),
    ('two_lf_bad_char', b'123456786\n\n', 'bad-char'),
    ('eleven_digits_bad_length', b'12345678901', 'bad-length'),
    ('eight_digits_bad_length', b'12345678', 'bad-length'),
    ('ten_digits_bad_length', b'1234567890', 'bad-length'),
    ('letter_wins_over_bad_length', b'1234567890A', 'bad-char'),
    ('nul_bad_char', b'123456786\0', 'bad-char'),
    ('plus_bad_char', b'+12345678', 'bad-char'),
]:
    setattr(ByteTests, 'test_' + name, byte_test(data, verdict))


class CheckDigitTests(unittest.TestCase):
    def test_remainder_10_body_20000001_every_ending(self):
        for digit in b'0123456789':
            self.assertEqual(validate(b'20000001' + bytes([digit])), (None, 'bad-check'))

    def test_remainder_10_body_00000004_every_ending(self):
        for digit in b'0123456789':
            self.assertEqual(validate(b'00000004' + bytes([digit])), (None, 'bad-check'))

    def test_clean_without_lf_and_with_lf_same_digits(self):
        self.assertEqual(validate(b'123456786'), ('123456786', None))
        self.assertEqual(validate(b'123456786\n'), ('123456786', None))


def check_test(code, passes):
    def test(self):
        expected = (code.decode(), None) if passes else (None, 'bad-check')
        self.assertEqual(validate(code), expected)
    return test


for name, code, passes in [
    ('clean_123456786', b'123456786', True),
    ('complement_is_not_the_digit', b'123456785', False),
    ('remainder_0_sum_0', b'000000000', True),
    ('remainder_0_sum_11', b'300000010', True),
    ('remainder_0_sum_22', b'000000210', True),
    ('remainder_0_wrong_digit', b'000000001', False),
    ('remainder_1', b'000000071', True),
    ('remainder_2', b'000000032', True),
    ('remainder_3', b'100000033', True),
    ('remainder_4', b'000000064', True),
    ('remainder_5', b'000000025', True),
    ('remainder_6_short_body', b'000000096', True),
    ('remainder_7', b'000000057', True),
    ('remainder_8', b'000000018', True),
    ('remainder_9', b'000000089', True),
]:
    setattr(CheckDigitTests, 'test_' + name, check_test(code, passes))


class CliStdoutTests(unittest.TestCase):
    def test_usage_stderr_only(self):
        self.assertEqual(run_main([]), (2, b'', USAGE))

    def test_module_package_subprocess(self):
        self.assertEqual(run_module('lt_entity_check', ['samples/clean.txt']), (0, b'lt-entity-check 123456786\n', b''))

    def test_module_cli_subprocess(self):
        self.assertEqual(run_module('lt_entity_check.cli', ['samples/clean.txt']), (0, b'lt-entity-check 123456786\n', b''))


def cli_test(path, status, output, digest=None):
    def test(self):
        self.assertEqual(run_main([path]), (status, output, b''))
        if digest is not None:
            self.assertEqual(hashlib.md5(output).hexdigest(), digest)
    return test


for name, path, status, output, digest in [
    ('clean_stdout_md5_shape', 'clean.txt', 0, b'lt-entity-check 123456786\n', '95024c7dde0e0e34d5fbb40fd2eec017'),
    ('bad_check_stdout', 'bad-check.txt', 1, b'error bad-check\n', 'de7b50bd37fe82697068743acd95f631'),
    ('bad_char_stdout', 'bad-char.txt', 1, b'error bad-char\n', '28cb02d3cdfee6fee6925c2200b23312'),
    ('bad_length_stdout', 'bad-length.txt', 1, b'error bad-length\n', '2cb2171f55a9298af15610676dccb6bf'),
    ('too_large_stdout', 'too-large.bin', 1, b'error too-large\n', 'cfae5a5ed3d6f1cd8f9b0cff613875c8'),
    ('unreadable_stdout', 'no-such-file.txt', 1, b'error unreadable\n', '6c7671a3105004067f7fedbae1e8e249'),
    ('sixty_four_digits_plus_lf_is_too_large', 'sixty-four-digits-plus-lf.bin', 1, b'error too-large\n', None),
    ('sixty_three_digits_plus_lf_is_bad_length', 'sixty-three-digits-lf.txt', 1, b'error bad-length\n', None),
    ('clean_no_lf_cli', 'clean-no-lf.txt', 0, b'lt-entity-check 123456786\n', None),
    ('empty_file_cli', 'empty.txt', 1, b'error bad-length\n', None),
    ('lone_lf_file_cli', 'lone-lf.txt', 1, b'error bad-length\n', None),
    ('no_lf_file_still_passes', 'clean.txt', 0, b'lt-entity-check 123456786\n', None),
]:
    setattr(CliStdoutTests, 'test_' + name, cli_test('samples/' + path, status, output, digest))
