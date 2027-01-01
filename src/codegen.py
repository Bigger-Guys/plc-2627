"""Gerador de codigo: percorre a AST (ja validada) e emite instrucoes EWVM."""

import re

from .ast_nodes import (
    Program,
    Variable,
    ArrayVariable,
    Number,
    String,
    Logical,
    BinaryOp,
    UnaryOp,
    FunctionCall,
    constant_integer,
)
from .errors import CodeGenError
from .ewvm import EWVM


# operador -> (instrucao inteira, instrucao real)
ARITHMETIC = {
    "PLUS": ("add", "fadd"),
    "MINUS": ("sub", "fsub"),
    "TIMES": ("mul", "fmul"),
    "DIVIDE": ("div", "fdiv"),
}

COMPARISONS = {
    "LT": ("inf", "finf"),
    "LE": ("infeq", "finfeq"),
    "GT": ("sup", "fsup"),
    "GE": ("supeq", "fsupeq"),
}


class CodeGenerator:

    def __init__(self):
        self.reset()

    def reset(self):
        self.vm = EWVM()
        self.variables = {}      # nome -> tipo, posicao em gp, array, tamanho
        self.global_count = 0    # proxima posicao livre em gp
        self.label_counter = 0   # para labels internos

    # ---------------------------------------------------------
    # PROGRAMA
    # ---------------------------------------------------------

    def generate(self, program: Program):

        self.reset()
        self.prepare_declarations(program)

        # 1. Gerar primeiro o corpo: e ele que pede temporarios.
        for statement in program.statements:
            self.visit(statement)

        self.vm.emit("stop")
        body = self.vm.instructions

        # 2. So agora se sabe quantas posicoes globais reservar.
        self.vm.instructions = []

        if self.global_count > 0:
            self.vm.emit("pushn", self.global_count)

        for info in self.variables.values():
            if info["is_array"]:
                self.vm.emit("pushi", info["size"])
                self.vm.emit("allocn")
                self.vm.emit("storeg", info["index"])

        self.vm.emit("start")
        self.vm.instructions += body

        return self.vm.get_code()

    def prepare_declarations(self, program):

        for declaration in program.declarations:
            for declarator in declaration.variables:

                name = declarator.name.upper()

                if name in self.variables:
                    raise CodeGenError(f"Variable '{name}' already declared.")

                is_array = declarator.dimensions is not None
                size = None

                if is_array:
                    size = constant_integer(declarator.dimensions[0])

                    if size is None or size <= 0:
                        raise CodeGenError(f"Invalid array size for '{name}'.")

                # Escalar: gp[index] guarda o valor.
                # Array: gp[index] guarda o endereco do bloco na heap.
                self.variables[name] = {
                    "type": declaration.var_type.upper(),
                    "index": self.allocate_global(),
                    "is_array": is_array,
                    "size": size,
                }

    def allocate_global(self):
        index = self.global_count
        self.global_count += 1
        return index

    def get_variable(self, name):

        name = name.upper()

        if name not in self.variables:
            raise CodeGenError(f"Variable '{name}' was not declared.")

        return self.variables[name]

    # ---------------------------------------------------------
    # VISITOR
    # ---------------------------------------------------------

    def visit(self, node):

        method_name = f"visit_{type(node).__name__.lower()}"
        method = getattr(self, method_name, None)

        if method is None:
            raise CodeGenError(
                f"Code generation not implemented for {type(node).__name__}."
            )

        return method(node)

    # ---------------------------------------------------------
    # TIPOS
    # ---------------------------------------------------------

    def expression_type(self, node):

        if isinstance(node, Number):
            return node.number_type

        if isinstance(node, Logical):
            return "LOGICAL"

        if isinstance(node, String):
            return "STRING"

        if isinstance(node, (Variable, ArrayVariable)):
            return self.get_variable(node.name)["type"]

        if isinstance(node, UnaryOp):
            return self.expression_type(node.operand)

        if isinstance(node, FunctionCall):
            return self.expression_type(node.arguments[0])

        if isinstance(node, BinaryOp):

            if node.operator in ARITHMETIC or node.operator == "POWER":
                types = {
                    self.expression_type(node.left),
                    self.expression_type(node.right),
                }
                return "REAL" if "REAL" in types else "INTEGER"

            return "LOGICAL"

        raise CodeGenError(f"Unknown expression: {type(node).__name__}.")

    def value_as(self, node, target_type):
        """Empilha o valor da expressao, convertido para target_type."""

        source_type = self.expression_type(node)
        self.visit(node)

        if source_type == "INTEGER" and target_type == "REAL":
            self.vm.emit("itof")

        elif source_type == "REAL" and target_type == "INTEGER":
            self.vm.emit("ftoi")

    # ---------------------------------------------------------
    # EXPRESSOES
    # ---------------------------------------------------------

    def visit_number(self, node):

        if node.number_type == "INTEGER":
            self.vm.emit("pushi", int(node.value))
        else:
            self.vm.emit("pushf", float(node.value))

    def visit_logical(self, node):
        self.vm.emit("pushi", 1 if node.value else 0)

    def visit_variable(self, node):

        info = self.get_variable(node.name)
        self.vm.emit("pushg", info["index"])

    def visit_arrayvariable(self, node):

        self.element_address(node)
        self.vm.emit("loadn")

    def element_address(self, node):
        """Empilha [endereco base, indice a partir de 0]."""

        info = self.get_variable(node.name)

        if not info["is_array"]:
            raise CodeGenError(f"Variable '{node.name}' is not an array.")

        self.vm.emit("pushg", info["index"])
        self.visit(node.index)
        self.vm.emit("pushi", 1)   # Fortran conta a partir de 1
        self.vm.emit("sub")

    def visit_binaryop(self, node):

        operator = node.operator

        if operator == "POWER":
            self.power(node)
            return

        if operator in {"AND", "OR"}:
            self.visit(node.left)
            self.visit(node.right)
            self.vm.emit(operator.lower())
            return

        # Aritmetica e comparacoes: os dois lados no mesmo tipo.
        types = {
            self.expression_type(node.left),
            self.expression_type(node.right),
        }
        numeric_type = "REAL" if "REAL" in types else "INTEGER"

        self.value_as(node.left, numeric_type)
        self.value_as(node.right, numeric_type)

        if operator in ARITHMETIC or operator in COMPARISONS:
            table = ARITHMETIC if operator in ARITHMETIC else COMPARISONS
            integer_instruction, real_instruction = table[operator]

            self.vm.emit(
                real_instruction
                if numeric_type == "REAL"
                else integer_instruction
            )
            return

        # equal serve para inteiros e reais
        if operator in {"EQ", "NE"}:
            self.vm.emit("equal")

            if operator == "NE":
                self.vm.emit("not")

            return

        raise CodeGenError(f"Unsupported binary operator: '{operator}'.")

    def power(self, node):
        """base ** expoente (inteiro), calculado com um ciclo."""

        result_type = self.expression_type(node)
        real = result_type == "REAL"

        base = self.allocate_global()
        exponent = self.allocate_global()
        result = self.allocate_global()

        positive_label = self.new_label("pow_positive")
        loop_label = self.new_label("pow_loop")
        end_label = self.new_label("pow_end")

        self.value_as(node.left, result_type)
        self.vm.emit("storeg", base)
        self.visit(node.right)
        self.vm.emit("storeg", exponent)

        # Expoente negativo: base = 1/base e expoente = -expoente.
        # (em inteiros, 1/2 = 0, tal como em Fortran)
        self.vm.emit("pushg", exponent)
        self.vm.emit("pushi", 0)
        self.vm.emit("inf")
        self.vm.emit("jz", positive_label)

        self.push_one(real)
        self.vm.emit("pushg", base)
        self.vm.emit("fdiv" if real else "div")
        self.vm.emit("storeg", base)

        self.vm.emit("pushi", 0)
        self.vm.emit("pushg", exponent)
        self.vm.emit("sub")
        self.vm.emit("storeg", exponent)

        self.vm.label(positive_label)
        self.push_one(real)
        self.vm.emit("storeg", result)

        self.vm.label(loop_label)
        self.vm.emit("pushg", exponent)
        self.vm.emit("pushi", 0)
        self.vm.emit("sup")
        self.vm.emit("jz", end_label)

        self.vm.emit("pushg", result)
        self.vm.emit("pushg", base)
        self.vm.emit("fmul" if real else "mul")
        self.vm.emit("storeg", result)

        self.vm.emit("pushg", exponent)
        self.vm.emit("pushi", 1)
        self.vm.emit("sub")
        self.vm.emit("storeg", exponent)
        self.vm.emit("jump", loop_label)

        self.vm.label(end_label)
        self.vm.emit("pushg", result)

    def push_one(self, real):
        if real:
            self.vm.emit("pushf", 1.0)
        else:
            self.vm.emit("pushi", 1)

    def visit_unaryop(self, node):

        operator = node.operator

        if operator == "PLUS":
            self.visit(node.operand)

        elif operator == "MINUS":
            self.visit(node.operand)

            if self.expression_type(node.operand) == "REAL":
                self.vm.emit("pushf", -1.0)
                self.vm.emit("fmul")
            else:
                self.vm.emit("pushi", -1)
                self.vm.emit("mul")

        elif operator == "NOT":
            self.visit(node.operand)
            self.vm.emit("not")

        else:
            raise CodeGenError(f"Unsupported unary operator: '{operator}'.")

    def visit_functioncall(self, node):

        name = node.function_name.upper()

        if name != "MOD":
            raise CodeGenError(f"Unsupported function: '{name}'.")

        for argument in node.arguments:
            self.visit(argument)

        self.vm.emit("mod")

    # ---------------------------------------------------------
    # ATRIBUICAO
    # ---------------------------------------------------------

    def visit_assignment(self, node):

        target = node.variable
        target_type = self.expression_type(target)

        if isinstance(target, ArrayVariable):
            # storen espera: endereco, indice, valor
            self.element_address(target)
            self.value_as(node.expression, target_type)
            self.vm.emit("storen")

        else:
            info = self.get_variable(target.name)
            self.value_as(node.expression, target_type)
            self.vm.emit("storeg", info["index"])

    # ---------------------------------------------------------
    # PRINT / READ
    # ---------------------------------------------------------

    def visit_print(self, node):

        for expression in node.expressions:

            if isinstance(expression, String):
                self.emit_text(expression.value)
                continue

            expression_type = self.expression_type(expression)
            self.visit(expression)

            if expression_type == "INTEGER":
                self.vm.emit("writei")

            elif expression_type == "REAL":
                self.vm.emit("writef")

            else:
                self.print_logical()

        self.vm.emit("writeln")

    def print_logical(self):
        # Fortran escreve T ou F, nao 1 ou 0.
        false_label = self.new_label("print_false")
        end_label = self.new_label("print_end")

        self.vm.emit("jz", false_label)
        self.emit_text("T")
        self.vm.emit("jump", end_label)
        self.vm.label(false_label)
        self.emit_text("F")
        self.vm.label(end_label)

    def emit_text(self, text):
        """Escreve um texto constante, contornando os limites da VM."""

        # Separar aspas e barras; o resto vai em blocos de 100.
        for part in re.split(r'(["\\])', text):

            if part in ('"', "\\"):
                self.vm.emit("pushi", ord(part))
                self.vm.emit("writechr")
                continue

            for start in range(0, len(part), EWVM.MAX_STRING):
                self.vm.emit("pushs", part[start:start + EWVM.MAX_STRING])
                self.vm.emit("writes")

    def visit_read(self, node):

        for variable in node.variables:

            variable_type = self.expression_type(variable)

            if variable_type == "LOGICAL":
                raise CodeGenError("READ of LOGICAL is not supported.")

            is_element = isinstance(variable, ArrayVariable)

            if is_element:
                self.element_address(variable)

            self.vm.emit("read")
            self.vm.emit("atoi" if variable_type == "INTEGER" else "atof")

            if is_element:
                self.vm.emit("storen")
            else:
                info = self.get_variable(variable.name)
                self.vm.emit("storeg", info["index"])

    # ---------------------------------------------------------
    # IF
    # ---------------------------------------------------------

    def visit_ifstatement(self, node):

        else_label = self.new_label("else")
        end_label = self.new_label("endif")

        self.visit(node.condition)
        self.vm.emit("jz", else_label)

        for statement in node.true_statements:
            self.visit(statement)

        if node.false_statements is not None:
            self.vm.emit("jump", end_label)
            self.vm.label(else_label)

            for statement in node.false_statements:
                self.visit(statement)

            self.vm.label(end_label)

        else:
            self.vm.label(else_label)

    # ---------------------------------------------------------
    # CICLO DO
    # ---------------------------------------------------------

    def visit_doloop(self, node):

        variable = self.get_variable(node.variable.name)["index"]

        # Limite e passo sao calculados uma unica vez.
        end_index = self.allocate_global()
        step_index = self.allocate_global()

        test_label = self.new_label("do_test")
        negative_label = self.new_label("do_negative")
        body_label = self.new_label("do_body")
        exit_label = self.new_label("do_exit")

        # Avaliar inicio, limite e passo ANTES de alterar a variavel.
        self.visit(node.start)
        self.visit(node.end)
        self.vm.emit("storeg", end_index)

        if node.step is None:
            self.vm.emit("pushi", 1)
        else:
            self.visit(node.step)

        self.vm.emit("storeg", step_index)
        self.vm.emit("storeg", variable)

        self.vm.label(test_label)

        self.vm.emit("pushg", step_index)
        self.vm.emit("pushi", 0)
        self.vm.emit("sup")
        self.vm.emit("jz", negative_label)

        # Passo positivo: variavel <= limite
        self.vm.emit("pushg", variable)
        self.vm.emit("pushg", end_index)
        self.vm.emit("infeq")
        self.vm.emit("jz", exit_label)
        self.vm.emit("jump", body_label)

        # Passo negativo: variavel >= limite
        self.vm.label(negative_label)
        self.vm.emit("pushg", variable)
        self.vm.emit("pushg", end_index)
        self.vm.emit("supeq")
        self.vm.emit("jz", exit_label)

        self.vm.label(body_label)

        for statement in node.statements:
            self.visit(statement)

        # O "10 CONTINUE" e aqui: GOTO 10 salta para o incremento.
        self.vm.label(self.fortran_label(node.label))

        self.vm.emit("pushg", variable)
        self.vm.emit("pushg", step_index)
        self.vm.emit("add")
        self.vm.emit("storeg", variable)
        self.vm.emit("jump", test_label)

        self.vm.label(exit_label)

    # ---------------------------------------------------------
    # GOTO / LABEL / CONTINUE
    # ---------------------------------------------------------

    def visit_goto(self, node):
        self.vm.emit("jump", self.fortran_label(node.label))

    def visit_labelledstatement(self, node):
        self.vm.label(self.fortran_label(node.label))
        self.visit(node.statement)

    def visit_continue(self, node):
        pass

    # ---------------------------------------------------------
    # LABELS
    # ---------------------------------------------------------

    def new_label(self, prefix):
        self.label_counter += 1
        return f"__{prefix}_{self.label_counter}"

    def fortran_label(self, label):
        return f"__fortran_{label}"
