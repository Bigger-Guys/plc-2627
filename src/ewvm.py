"""Emissor de codigo EWVM: valida instrucoes e produz o texto do ficheiro .vm."""

from decimal import Decimal

from .errors import CodeGenError


class EWVM:

    # Instrucoes sem argumentos
    NO_ARGUMENTS = {
        "add", "sub", "mul", "div", "mod", "not",
        "inf", "infeq", "sup", "supeq", "equal",
        "and", "or",

        "fadd", "fsub", "fmul", "fdiv",
        "fcos", "fsin", "finf", "finfeq",
        "fsup", "fsupeq",

        "atoi", "atof", "itof", "ftoi", "stri", "strf",

        "padd", "concat", "chrcode", "strlen", "charat",

        "pushsp", "pushfp", "pushgp",

        "dupn", "copyn", "popn", "swap",

        "allocn", "storen", "loadn",

        "free", "popst",

        "read", "writei", "writef", "writes",
        "writeln", "writechr",

        "call", "return",

        "start", "stop", "nop",
    }

    # Instrucoes com um argumento
    ONE_ARGUMENT = {
        "pushi", "pushn", "pushf", "pushs",
        "pushg", "pushl", "pushst",
        "dup", "copy", "pop",
        "storeg", "storel", "store", "load",
        "alloc", "pusha", "jump", "jz", "err",
    }

    # Instrucoes com dois argumentos (separados por virgula)
    TWO_ARGUMENTS = {"check"}

    # A VM corta as strings a partir deste tamanho
    MAX_STRING = 100

    def __init__(self):
        self.instructions = []
        self.labels = set()
        self.references = set()

    def emit(self, instruction, *arguments):

        instruction = instruction.lower()

        if instruction in self.NO_ARGUMENTS:
            expected = 0
        elif instruction in self.ONE_ARGUMENT:
            expected = 1
        elif instruction in self.TWO_ARGUMENTS:
            expected = 2
        else:
            raise CodeGenError(f"Unknown EWVM instruction: '{instruction}'.")

        if len(arguments) != expected:
            raise CodeGenError(
                f"Instruction '{instruction}' expects {expected} "
                f"argument(s), got {len(arguments)}."
            )

        if instruction in {"jump", "jz", "pusha"}:
            self.references.add(str(arguments[0]))

        if instruction in {"pushs", "err"}:
            formatted = self._format_string(str(arguments[0]))
        elif instruction == "pushf":
            formatted = self._format_float(arguments[0])
        else:
            formatted = ", ".join(str(argument) for argument in arguments)

        line = instruction

        if arguments:
            line += " " + formatted

        self.instructions.append(line)

    def _format_string(self, text):
        # A EWVM nao tem sequencias de escape: uma aspa termina a string
        # e "\n" vira mudanca de linha. Esses caracteres tem de ser
        # escritos com writechr (ver CodeGenerator.emit_text).
        if '"' in text or "\\" in text or "\n" in text:
            raise CodeGenError(f"String not representable in EWVM: {text!r}")

        if len(text) > self.MAX_STRING:
            raise CodeGenError("EWVM strings are limited to 100 characters.")

        return f'"{text}"'

    def _format_float(self, value):
        # A gramatica da VM nao aceita, por exemplo, 1.5e-05:
        # escrever sempre em notacao decimal.
        text = format(Decimal(repr(float(value))), "f")
        return text if "." in text else text + ".0"

    # Labels

    def label(self, name):

        name = str(name)

        if name in self.labels:
            raise CodeGenError(f"Label '{name}' is already defined.")

        self.labels.add(name)
        self.instructions.append(f"{name}:")

    def validate_labels(self):

        undefined = self.references - self.labels

        if undefined:
            raise CodeGenError(f"Undefined EWVM labels: {sorted(undefined)}")

    # Output

    def get_code(self):

        self.validate_labels()

        return "\n".join(self.instructions) + "\n"

    def write(self, filename):

        code = self.get_code()

        with open(filename, "w", encoding="utf-8") as file:
            file.write(code)
