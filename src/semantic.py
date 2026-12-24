import re
from .ast_nodes import Program
from .symbol_table import SymbolTable
from errors import (
    SemanticError,

)

class SemanticAnalyzer:

    def __init__(self):
        self.symbol_table = SymbolTable()
        self.current_type = None
        self.labels = {}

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
