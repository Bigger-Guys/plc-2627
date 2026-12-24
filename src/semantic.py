import re
from .ast_nodes import Program
from .symbol_table import SymbolTable
from errors import (
    SemanticError,

)

class SemanticAnalyzer:

    def __init__(self):
        self.symbol_table = SymbolTable()

    def analyze(self, program: Program):
        self.visit(program)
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
        pass

    # Declarations and variables
    def visit_declaration(self, node):
        pass

    def visit_declarator(self, node):
        pass

    def declare_variable(self, name, var_type):
        pass

    def check_variable_declared(self, name):
        pass

    def get_variable_type(self, name):
        pass

    def visit_variable(self, node):
        pass

    def visit_array_variable(self, node):
        pass

    # Values and expressions
    def visit_number(self, node):
        pass

    def visit_string(self, node):
        pass

    def visit_boolean(self, node):
        pass

    def visit_binary_op(self, node):
        pass

    def visit_unary_op(self, node):
        pass

    def get_expression_type(self, node):
        pass

    def check_type_compatibility(self, type1, type2):
        pass

    def check_assignment_compatibility(self, target_type, expression_type):
        pass

    # Statements
    def visit_assignment(self, node):
        pass

    def visit_print(self, node):
        pass

    def visit_read(self, node):
        pass

    def visit_if_statement(self, node):
        pass

    def visit_do_loop(self, node):
        pass

    def visit_goto(self, node):
        pass

    def visit_continue(self, node):
        pass

    def visit_labelled_statement(self, node):
        pass

    # Labels
    def register_label(self, label):
        pass

    def check_duplicate_label(self, label):
        pass

    def check_label_exists(self, label):
        pass

    def validate_labels(self):
        pass

    # Optional function/subroutine support
    def visit_function_call(self, node):
        pass

    def visit_call_statement(self, node):
        pass
