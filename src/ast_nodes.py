#  General 
class Program: 
    def __init__(self, declarations, statements):
        self.declarations = declarations
        self.statements = statements

class Declaration: 
    def __init__(self, var_type, var_name):
        self.var_type = var_type
        self.var_name = var_name

class Variable: 
    def __init__(self, name):
        self.name = name

class ArrayVariable:
    def __init__(self, name, index):
        self.name = name
        self.index = index

# Var types 
class Number: 
    def __init__(self, value):
        self.value = value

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
class FunctionCall:
    def __init__(self, function_name, arguments):
        self.function_name = function_name
        self.arguments = arguments

class Assignment:
    def __init__(self, variable, expression):
        self.variable = variable
        self.expression = expression

class Print:
    def __init__(self, expression):
        self.expression = expression

class Read:
    def __init__(self, variable):
        self.variable = variable

class LabelledStatement:
    def __init__(self, label, statement):
        self.label = label
        self.statement = statement

# Conditional Statements

class IfStatement:
    def __init__(self, condition, true_statements, false_statements=None):
        self.condition = condition
        self.true_statements = true_statements
        self.false_statements = false_statements

class DoLoop:
    def __init__(self, condition, statements):
        self.condition = condition
        self.statements = statements

class Goto:
    def __init__(self, label):
        self.label = label

class Continue:
    def __init__(self):
        pass

