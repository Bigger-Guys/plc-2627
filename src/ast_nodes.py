# General
class Program:
    def __init__(self, name, declarations, statements):
        self.name = name
        self.declarations = declarations
        self.statements = statements


class Declaration:
    def __init__(self, var_type, variables):
        self.var_type = var_type
        self.variables = variables


# Used for variable declarations, including arrays
class Declarator:
    def __init__(self, name, dimensions=None):
        self.name = name
        self.dimensions = dimensions



# Variables and Values
class Variable:
    def __init__(self, name):
        self.name = name


class ArrayVariable:
    def __init__(self, name, index):
        self.name = name
        self.index = index


class Number:
    def __init__(self, value, number_type):
        self.value = value
        self.number_type = number_type


class String:
    def __init__(self, value):
        self.value = value


class Boolean:
    def __init__(self, value):
        self.value = value


# Operations
class BinaryOp:
    def __init__(self, left, operator, right):
        self.left = left
        self.operator = operator
        self.right = right


class UnaryOp:
    def __init__(self, operator, operand):
        self.operator = operator
        self.operand = operand



# Statements
class Assignment:
    def __init__(self, variable, expression):
        self.variable = variable
        self.expression = expression


class Print:
    def __init__(self, expressions):
        self.expressions = expressions


class Read:
    def __init__(self, variables):
        self.variables = variables


class LabelledStatement:
    def __init__(self, label, statement):
        self.label = label
        self.statement = statement


# Conditional Statements
class IfStatement:
    def __init__(self, condition, true_statements,
                 false_statements=None):
        self.condition = condition
        self.true_statements = true_statements
        self.false_statements = false_statements


class DoLoop:
    def __init__(self, label, variable, start, end,
                 step, statements):
        self.label = label
        self.variable = variable
        self.start = start
        self.end = end
        self.step = step
        self.statements = statements


class Goto:
    def __init__(self, label):
        self.label = label


class Continue:
    pass


# Para Extensao ( + tarde )
class FunctionCall:
    def __init__(self, function_name, arguments):
        self.function_name = function_name
        self.arguments = arguments


class CallStatement:
    def __init__(self, subroutine_name, arguments):
        self.subroutine_name = subroutine_name
        self.arguments = arguments


class Return:
    pass
