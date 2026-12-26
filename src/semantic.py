import re

from .ast_nodes import (
    Program,
    Declaration,
    Declarator,
    Variable,
    ArrayVariable,
    Number,
    String,
    Logical,
    BinaryOp,
    UnaryOp,
    Assignment,
    Print,
    Read,
    LabelledStatement,
    IfStatement,
    DoLoop,
    Goto,
    Continue,
    FunctionCall,
    CallStatement,
    Return,
)

from .symbol_table import SymbolTable
from .errors import SemanticError


class SemanticAnalyzer:

    def __init__(self):
        self.symbol_table = SymbolTable()
        self.current_type = None

        self.labels = set()
        self.referenced_labels = set()

    # Main visit

    def analyze(self, program: Program):
        self.symbol_table = SymbolTable()
        self.current_type = None
        self.labels = set()
        self.referenced_labels = set()

        self.visit(program)
        self.validate_labels()

        return program


    def visit(self, node):
        if node is None:
            return None

        class_name = type(node).__name__

        method_suffix = re.sub(
            r"(?<!^)(?=[A-Z])",
            "_",
            class_name
        ).lower()

        method_name = f"visit_{method_suffix}"

        method = getattr(self, method_name, None)

        if method is None:
            raise SemanticError(
                f"No semantic method defined for {class_name}."
            )

        return method(node)


    # Program & declarations

    def visit_program(self, node):
        for declaration in node.declarations:
            self.visit(declaration)

        for statement in node.statements:
            self.visit(statement)

    def visit_declaration(self, node):
        self.current_type = node.var_type.upper()

        for declarator in node.variables:
            self.visit(declarator)

    def visit_declarator(self, node):
        name = node.name.upper()
        var_type = self.current_type

        is_array = node.dimensions is not None
        size = None

        if is_array:
            if len(node.dimensions) != 1:
                raise SemanticError(
                    f"Array '{name}' must have exactly one dimension "
                    "in the currently supported subset."
                )

            dimension = node.dimensions[0]
            dimension_type = self.visit(dimension)

            if dimension_type != "INTEGER":
                raise SemanticError(
                    f"Dimension of array '{name}' must be INTEGER."
                )

            size = self._constant_integer(dimension)

            if size is None or size <= 0:
                raise SemanticError(
                    f"Dimension of array '{name}' must be a "
                    "positive integer constant."
                )

        self.declare_variable(
            name,
            var_type,
            is_array,
            size
        )

    def declare_variable(
        self,
        name,
        var_type,
        is_array=False,
        size=None
    ):
        name = name.upper()

        if self.symbol_table.exists(name):
            raise SemanticError(
                f"Variable '{name}' is already declared."
            )

        self.symbol_table.add_symbol(
            name,
            var_type,
            is_array,
            size
        )

    # Variable verif

    def check_variable_declared(self, name):
        name = name.upper()

        if not self.symbol_table.exists(name):
            raise SemanticError(
                f"Variable '{name}' is not declared."
            )

    def get_variable_type(self, name):
        name = name.upper()

        self.check_variable_declared(name)

        return self.symbol_table.get_type(name)

    def visit_variable(self, node):
        name = node.name.upper()

        self.check_variable_declared(name)

        if self.symbol_table.is_array(name):
            raise SemanticError(
                f"Array '{name}' must be accessed using an index."
            )

        return self.get_variable_type(name)

    def visit_array_variable(self, node):
        name = node.name.upper()

        self.check_variable_declared(name)

        if not self.symbol_table.is_array(name):
            raise SemanticError(
                f"Variable '{name}' is not an array."
            )

        index_type = self.visit(node.index)

        if index_type != "INTEGER":
            raise SemanticError(
                f"Index of array '{name}' must be INTEGER."
            )

        index = self._constant_integer(node.index)
        symbol = self.symbol_table.get_symbol(name)
        if symbol is None:
            raise SemanticError(
                f"Array '{name}' is not declared."
            )

        size = symbol.size

        if index is not None and (index < 1 or index > size):
            raise SemanticError(
                f"Index {index} is outside the bounds of array "
                f"'{name}' (1 to {size})."
            )

        return self.get_variable_type(name)

    # Literal values 

    def visit_number(self, node):
        if node.number_type not in {"INTEGER", "REAL"}:
            raise SemanticError(
                f"Invalid number type: '{node.number_type}'."
            )

        return node.number_type

    def visit_string(self, node):
        return "STRING"

    def visit_logical(self, node):
        return "LOGICAL"

    # Expressions

    def visit_binary_op(self, node):
        left_type = self.visit(node.left)
        right_type = self.visit(node.right)

        operator = node.operator

        arithmetic_operators = {
            "+", "-", "*", "/", "**",
            "ADD", "MINUS", "TIMES", "DIVIDE", "POWER"
        }

        comparison_operators = {
            "==", "!=", "<", "<=", ">", ">=",
            "EQ", "NE", "LT", "LE", "GT", "GE"
        }

        logical_operators = {"AND", "OR"}

        numeric_types = {"INTEGER", "REAL"}

        # Arithmetic op
        if operator in arithmetic_operators:
            if (
                left_type not in numeric_types
                or right_type not in numeric_types
            ):
                raise SemanticError(
                    f"Operator '{operator}' requires numeric operands."
                )

            result_type = self.check_type_compatibility(
                left_type,
                right_type
            )

            if operator in {"/", "DIVIDE"}:
                return "REAL"

            return result_type

        # Compare
        if operator in comparison_operators:
            if (
                left_type not in numeric_types
                or right_type not in numeric_types
            ):
                raise SemanticError(
                    f"Operator '{operator}' requires numeric operands."
                )

            self.check_type_compatibility(
                left_type,
                right_type
            )

            return "LOGICAL"

        # Logical op
        if operator in logical_operators:
            if left_type != "LOGICAL" or right_type != "LOGICAL":
                raise SemanticError(
                    f"Operator '{operator}' requires LOGICAL operands."
                )

            return "LOGICAL"

        raise SemanticError(
            f"Unknown binary operator: '{operator}'."
        )

    def visit_unary_op(self, node):
        operand_type = self.visit(node.operand)
        operator = node.operator

        if operator in {"+", "-", "ADD", "MINUS"}:
            if operand_type not in {"INTEGER", "REAL"}:
                raise SemanticError(
                    f"Unary operator '{operator}' requires "
                    "a numeric operand."
                )

            return operand_type

        if operator == "NOT":
            if operand_type != "LOGICAL":
                raise SemanticError(
                    "Operator 'NOT' requires a LOGICAL operand."
                )

            return "LOGICAL"

        raise SemanticError(
            f"Unknown unary operator: '{operator}'."
        )

    def get_expression_type(self, node):
        return self.visit(node)

    # Type compatibility

    def check_type_compatibility(self, type1, type2):
        numeric_types = {"INTEGER", "REAL"}

        if type1 in numeric_types and type2 in numeric_types:
            if "REAL" in {type1, type2}:
                return "REAL"

            return "INTEGER"

        if type1 == type2:
            return type1

        raise SemanticError(
            f"Type mismatch: '{type1}' and '{type2}' "
            "are not compatible."
        )

    def check_assignment_compatibility(
        self,
        target_type,
        expression_type
    ):
        if target_type == expression_type:
            return True

        if target_type == "REAL" and expression_type == "INTEGER":
            return True

        raise SemanticError(
            f"Cannot assign '{expression_type}' "
            f"to '{target_type}'."
        )

    # Statements

    def visit_assignment(self, node):
        target_type = self.visit(node.variable)
        expression_type = self.visit(node.expression)

        self.check_assignment_compatibility(
            target_type,
            expression_type
        )

    def visit_print(self, node):
        for expression in node.expressions:
            self.visit(expression)

    def visit_read(self, node):
        for variable in node.variables:
            self.visit(variable)

    def visit_if_statement(self, node):
        condition_type = self.visit(node.condition)

        if condition_type != "LOGICAL":
            raise SemanticError(
                f"IF condition must be LOGICAL, "
                f"got '{condition_type}'."
            )

        for statement in node.true_statements:
            self.visit(statement)

        if node.false_statements is not None:
            for statement in node.false_statements:
                self.visit(statement)

    def visit_do_loop(self, node):
        variable_type = self.visit(node.variable)

        if variable_type != "INTEGER":
            raise SemanticError(
                "DO loop variable must be INTEGER."
            )

        start_type = self.visit(node.start)
        end_type = self.visit(node.end)

        if start_type != "INTEGER" or end_type != "INTEGER":
            raise SemanticError(
                "DO loop start and end expressions must be INTEGER."
            )

        if node.step is not None:
            step_type = self.visit(node.step)

            if step_type != "INTEGER":
                raise SemanticError(
                    "DO loop step must be INTEGER."
                )

            step_value = self._constant_integer(node.step)

            if step_value == 0:
                raise SemanticError(
                    "DO loop step cannot be zero."
                )

        self.register_label(node.label)

        for statement in node.statements:
            self.visit(statement)

    def visit_goto(self, node):
        self.check_label_exists(node.label)

    def visit_continue(self, node):
        pass

    def visit_labelled_statement(self, node):
        self.register_label(node.label)
        self.visit(node.statement)

    def visit_return(self, node):
        pass

    # Labels

    def register_label(self, label):
        if label in self.labels:
            raise SemanticError(
                f"Label '{label}' is already defined."
            )

        self.labels.add(label)

    def check_label_exists(self, label):
        self.referenced_labels.add(label)

    def validate_labels(self):
        for label in self.referenced_labels:
            if label not in self.labels:
                raise SemanticError(
                    f"Label '{label}' is referenced but not defined."
                )

    # Function and subroutine calls

    def visit_function_call(self, node):
        function_name = node.function_name.upper()

        argument_types = [
            self.visit(argument)
            for argument in node.arguments
        ]

        if function_name == "MOD":
            if len(argument_types) != 2:
                raise SemanticError(
                    "MOD requires exactly two arguments."
                )

            first_type, second_type = argument_types

            if first_type not in {"INTEGER", "REAL"}:
                raise SemanticError(
                    "MOD arguments must be numeric."
                )

            if first_type != second_type:
                raise SemanticError(
                    "MOD arguments must have the same type."
                )

            return first_type

        raise SemanticError(
            f"Unknown or unsupported function: '{node.function_name}'."
        )

    def visit_call_statement(self, node):
        for argument in node.arguments:
            self.visit(argument)

    # Constant integer eval

    def _constant_integer(self, node):
        if isinstance(node, Number):
            if node.number_type == "INTEGER":
                return int(node.value)

            return None

        if isinstance(node, UnaryOp):
            value = self._constant_integer(node.operand)

            if value is None:
                return None

            if node.operator in {"+", "ADD"}:
                return value

            if node.operator in {"-", "MINUS"}:
                return -value

            return None

        if isinstance(node, BinaryOp):
            left = self._constant_integer(node.left)
            right = self._constant_integer(node.right)

            if left is None or right is None:
                return None

            operator = node.operator

            if operator in {"+", "ADD"}:
                return left + right

            if operator in {"-", "MINUS"}:
                return left - right

            if operator in {"*", "TIMES"}:
                return left * right

            if operator in {"**", "POWER"}:
                return left ** right

        return None