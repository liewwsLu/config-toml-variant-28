"""Разбор учебного языка и вычисление констант."""

import json
from pathlib import Path

from lark import Lark, UnexpectedInput, v_args
from lark.visitors import Transformer_NonRecursive, VisitError
import tomli_w


MIN_INTEGER = -(2 ** 63)
MAX_INTEGER = 2 ** 63 - 1
SINGLE_CHARACTER = 1
RESULTS_KEY = "__results"
PARSER = Lark.open(
    str(Path(__file__).with_name("language.lark")),
    parser="lalr",
    propagate_positions=True,
    maybe_placeholders=False,
)


class ConfigError(ValueError):
    """Ошибка с позицией во входном файле."""

    def __init__(self, position, message):
        super().__init__(f"{position.line}:{position.column}: {message}")


@v_args(meta=True, inline=True)
class Evaluator(Transformer_NonRecursive):
    """Вычисляет дерево в порядке объявлений."""

    def __init__(self):
        super().__init__()
        self.constants = {}

    def start(self, _position, *statements):
        """Собирает имена и результаты отдельных выражений."""
        results = [value for value in statements if value is not None]
        if results:
            self.constants[RESULTS_KEY] = results
        return self.constants

    def declaration(self, _position, name, value):
        """Записывает результат вычисления под уникальным именем."""
        if name in self.constants:
            raise ConfigError(name, f"константа «{name}» уже объявлена")
        self.constants[str(name)] = value

    def expression(self, position, value):
        """Проверяет, что целый результат представим в TOML."""
        if isinstance(value, int) and not MIN_INTEGER <= value <= MAX_INTEGER:
            raise ConfigError(position, "результат вне диапазона целых TOML")
        return value

    def reference(self, _position, name):
        """Находит значение ранее объявленной константы."""
        if name not in self.constants:
            raise ConfigError(name, f"неизвестная константа «{name}»")
        return self.constants[name]

    def octal(self, position, literal):
        """Читает восьмеричный литерал."""
        value = int(literal, 8)
        if value > MAX_INTEGER:
            raise ConfigError(position, "число вне диапазона целых TOML")
        return value

    def decimal(self, position, literal):
        """Читает десятичный аргумент выражения."""
        try:
            return int(literal)
        except ValueError as error:
            raise ConfigError(position, "слишком длинное число") from error

    def string(self, position, literal):
        """Раскрывает экранирование строки и проверяет кодировку."""
        value = json.loads(literal[1:])
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as error:
            message = "некорректный символ Unicode"
            raise ConfigError(position, message) from error
        return value

    def array(self, _position, *values):
        """Собирает элементы массива в исходном порядке."""
        return list(values)

    def ordinal(self, position, value):
        """Возвращает кодовую точку одного символа."""
        if not isinstance(value, str) or len(value) != SINGLE_CHARACTER:
            raise ConfigError(position, "ord() принимает строку из 1 символа")
        return ord(value)

    def add(self, position, left, right):
        """Складывает два целых числа."""
        require_integers(position, left, right)
        return left + right

    def subtract(self, position, left, right):
        """Вычитает правый операнд из левого."""
        require_integers(position, left, right)
        return left - right


def require_integers(position, left, right):
    """Проверяет типы операндов арифметики."""
    if not isinstance(left, int) or not isinstance(right, int):
        raise ConfigError(position, "для + и - требуются целые числа")


def translate(text):
    """Преобразует входной текст в TOML или выдаёт ConfigError."""
    try:
        tree = PARSER.parse(text)
        data = Evaluator().transform(tree)
    except UnexpectedInput as error:
        context = error.get_context(text).rstrip()
        raise ConfigError(error, f"синтаксическая ошибка\n{context}") from error
    except VisitError as error:
        if isinstance(error.orig_exc, ConfigError):
            raise error.orig_exc from error
        raise
    return tomli_w.dumps(data)
