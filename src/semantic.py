import re
from .ast_nodes import Program
from .symbol_table import SymbolTable
from .errors import SemanticError
class SemanticAnalyzer:

    def __init__(self):
        self.symbol_table = SymbolTable()
        self.current_type = None

        self.labels = set()
        self.referenced_labels = set()

    def analyze(self, program: Program):
        self.visit(program)
        self.validate_labels()
        return program

    def visit(self, node):
        class_name = type(node).__name__

        method_suffix = re.sub(
            r"(?<!^)(?=[A-Z])", # Negative lookbehind para nao olhar para o primeiro caracter seguido dum lookahead para todas as maiusculas 
            "_", # Mete um underscore entre as palavras
            class_name
        ).lower()

        method_name = f"visit_{method_suffix}"

        method = getattr(self, method_name, None)

        if method is None:
            raise SemanticError(
                f"No semantic method defined for {class_name}"
            )

        return method(node)

    def visit_program(self, node):
        for declaration in node.declarations:
            self.visit(declaration)

        for statement in node.statements:
            self.visit(statement)

    # Declarations and variables
    def visit_declaration(self, node):
        self.current_type = node.var_type

        for declarator in node.variables:
            self.visit(declarator)

    def visit_declarator(self, node):
        name = node.name
        var_type = self.current_type

        is_array = node.dimensions is not None
        size = node.dimensions

        self.declare_variable(name, var_type, is_array, size)

    def declare_variable(self, name, var_type, is_array=False, size=None):
        if self.symbol_table.exists(name):
            raise SemanticError(
                f"Variable '{name}' is already declared."
            )

        self.symbol_table.add_symbol(name, var_type, is_array, size)

    def check_variable_declared(self, name):
        if not self.symbol_table.exists(name):
            raise SemanticError(
                f"Variable '{name}' is not declared."
            )

    def get_variable_type(self, name):
        if not self.symbol_table.exists(name):
            raise SemanticError(
                f"Variable '{name}' is not declared."
            )
        return self.symbol_table.get_type(name)

    def visit_variable(self, node):
        return self.get_variable_type(node.name)

    def visit_array_variable(self, node):
        self.check_variable_declared(node.name)

        var_type = self.get_variable_type(node.name)

        if not self.symbol_table.is_array(node.name):
            raise SemanticError(
                f"Variable '{node.name}' is not an array."
            )

        index_type = self.visit(node.index)

        if index_type != "INTEGER":
            raise SemanticError(
                f"Array index must be of type 'INTEGER', got '{index_type}'."
            )

        return var_type

    # Values and expressions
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

    def visit_binary_op(self, node):
        left_type = self.visit(node.left)
        right_type = self.visit(node.right)

        operator = node.operator

        arithmetic_operators = {"+", "-", "*", "/", "**"}
        comparison_operators = {
            "==", "!=", "<", "<=", ">", ">=",
            "EQ", "NE", "LT", "LE", "GT", "GE"
        }
        logical_operators = {"AND", "OR"}

        numeric_types = {"INTEGER", "REAL"}

        # aritmetica 
        if operator in arithmetic_operators:
            if left_type not in numeric_types or right_type not in numeric_types:
                raise SemanticError(
                    f"Operator '{operator}' requires numeric operands."
                )

            result_type = self.check_type_compatibility(
                left_type, right_type
            )

            if operator == "/":
                return "REAL"

            return result_type

        # comparaçoes
        if operator in comparison_operators:
            if left_type not in numeric_types or right_type not in numeric_types:
                raise SemanticError(
                    f"Operator '{operator}' requires numeric operands."
                )

            self.check_type_compatibility(left_type, right_type)
            return "LOGICAL"

        # op logicas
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

        # Sinais aritméticos
        if operator in {"+", "-"}:
            if operand_type not in {"INTEGER", "REAL"}:
                raise SemanticError(
                    f"Unary '{operator}' requires a numeric operand, "
                    f"got '{operand_type}'."
                )

            return operand_type

        # Negação lógica
        if operator == "NOT":
            if operand_type != "LOGICAL":
                raise SemanticError(
                    f"Operator 'NOT' requires a LOGICAL operand, "
                    f"got '{operand_type}'."
                )

            return "LOGICAL"

        raise SemanticError(
            f"Unknown unary operator: '{operator}'."
        )

    def get_expression_type(self, node):
        return self.visit(node)

    def check_type_compatibility(self, type1, type2):
        numeric_types = {"INTEGER", "REAL"}

        if type1 in numeric_types and type2 in numeric_types:
            if "REAL" in (type1, type2):
                return "REAL"
            return "INTEGER"

        if type1 == type2:
            return type1

        raise SemanticError(
            f"Type mismatch: '{type1}' and '{type2}' are not compatible."
        )

    def check_assignment_compatibility(self, target_type, expression_type):
        if target_type == expression_type:
            return True

        if target_type == "REAL" and expression_type == "INTEGER":
            return True

        raise SemanticError(
            f"Cannot assign '{expression_type}' to '{target_type}'."
        )

    # Statements

    def visit_assignment(self, node):
        target_type = self.visit(node.variable)
        expression_type = self.get_expression_type(node.expression)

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
                f"IF condition must be LOGICAL, got '{condition_type}'."
            )

        for statement in node.true_statements:
            self.visit(statement)

        if node.false_statements is not None:
            for statement in node.false_statements:
                self.visit(statement)


    def visit_do_loop(self, node):
        variable_type = self.get_variable_type(node.variable)

        if variable_type != "INTEGER":
            raise SemanticError(
                f"DO loop variable must be INTEGER, got '{variable_type}'."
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


# Labels

    def register_label(self, label):
        self.check_duplicate_label(label)
        self.labels.add(label)


    def check_duplicate_label(self, label):
        if label in self.labels:
            raise SemanticError(
                f"Label '{label}' is already defined."
            )


    def check_label_exists(self, label):
        self.referenced_labels.add(label)


    def validate_labels(self):
        for label in self.referenced_labels:
            if label not in self.labels:
                raise SemanticError(
                    f"Label '{label}' is referenced but not defined."
            )
    # Func calls 
    def visit_function_call(self, node):
        function_name = node.function_name.upper()

        # MOD(a, p)
        if function_name == "MOD":
            if len(node.arguments) != 2:
                raise SemanticError(
                    "MOD requires exactly two arguments."
                )

            first_type = self.visit(node.arguments[0])
            second_type = self.visit(node.arguments[1])

            if first_type != "INTEGER" or second_type != "INTEGER":
                raise SemanticError(
                    "MOD requires two INTEGER arguments."
                )

            return "INTEGER"

        raise SemanticError(
            f"Unknown or unsupported function: '{node.function_name}'."
        )

    def visit_call_statement(self, node):
        for argument in node.arguments:
            self.visit(argument)
