"""Проверки синтаксиса, вычислений и TOML-вывода."""

import tomllib
import unittest

from src.translator import ConfigError, translate


class TranslatorTests(unittest.TestCase):
    def test_octal_numbers_and_names(self):
        source = "port1 <- 0o12 Backup2 <- 0O17"
        self.assertEqual(
            tomllib.loads(translate(source)), {"port1": 10, "Backup2": 15}
        )

    def test_string_literals(self):
        source = r'title <- @"Привет \"мир\"\nC:\\tmp" empty <- @""'
        self.assertEqual(
            tomllib.loads(translate(source)),
            {"title": 'Привет "мир"\nC:\\tmp', "empty": ""},
        )

    def test_nested_arrays(self):
        source = 'value <- [0o10, @"да", [], [0O11, [.{3 - 1}.]]]'
        self.assertEqual(
            tomllib.loads(translate(source)),
            {"value": [8, "да", [], [9, [2]]]},
        )

    def test_arithmetic_and_references(self):
        source = "base <- 0o10\nwidth <- .{base - (0O2 + 3)}."
        self.assertEqual(
            tomllib.loads(translate(source)), {"base": 8, "width": 3}
        )
        self.assertEqual(
            tomllib.loads(translate("value <- .{5 - 8 - 1}."))["value"], -4
        )

    def test_ord_and_variable_named_ord(self):
        source = 'ord <- @"Я" code <- .{ord(ord) + ord(@"🦊")}.'
        self.assertEqual(
            tomllib.loads(translate(source)),
            {"ord": "Я", "code": ord("Я") + ord("🦊")},
        )

    def test_standalone_expressions(self):
        source = 'items <- [0o1] .{items}. .{@"готово"}. .{4 - 3}.'
        self.assertEqual(
            tomllib.loads(translate(source)),
            {"items": [1], "__results": [[1], "готово", 1]},
        )

    def test_empty_document(self):
        self.assertEqual(tomllib.loads(translate(" \n\t ")), {})

    def test_toml_integer_boundaries(self):
        source = (
            "max <- 0o777777777777777777777\n"
            "min <- .{0 - 9223372036854775808}."
        )
        output = tomllib.loads(translate(source))
        self.assertEqual(output, {"max": 2**63 - 1, "min": -(2**63)})

    def test_syntax_errors(self):
        invalid_sources = (
            "a <- 0o89",
            "a <- 0O",
            "a <- 12",
            "1name <- 0o1",
            "bad_name <- 0o1",
            'a <- "строка"',
            'a <- @"без конца',
            r'a <- @"\q"',
            "a <- [0o1 0o2]",
            "a <- [0o1, 0o2",
            "a <- .{1 +}.",
            "a <- .{1 * 2}.",
            "a <- .{1 + 2}",
            'a <- .{chr(@"A")}.',
        )
        for source in invalid_sources:
            with self.subTest(source=source):
                with self.assertRaisesRegex(
                    ConfigError, r"1:\d+: синтаксическая ошибка"
                ):
                    translate(source)

    def test_evaluation_errors(self):
        cases = {
            "a <- .{missing + 1}.": "неизвестная константа",
            "a <- 0o1\na <- 0o2": "уже объявлена",
            'a <- .{ord(@"")}.': r"ord\(\) принимает",
            'a <- .{ord(@"AB")}.': r"ord\(\) принимает",
            "a <- .{ord(1)}.": r"ord\(\) принимает",
            'a <- .{@"A" - 1}.': "требуются целые числа",
            'a <- .{1 + @"A"}.': "требуются целые числа",
            "a <- .{9223372036854775807 + 1}.": "вне диапазона",
            "a <- 0o1000000000000000000000": "вне диапазона",
            r'a <- @"\uD800"': "некорректный символ Unicode",
        }
        for source, message in cases.items():
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, message):
                    translate(source)
