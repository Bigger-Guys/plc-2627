# Base Compiler Error

class CompilerError(Exception):
    """Classe base para todos os erros do compilador"""
    pass


# Parser Errors

class ParserError(CompilerError):
    """Quando o parser encontra sintaxe inválida"""
    pass


# Semantic Errors

class SemanticError(CompilerError):
    """Classe base para todos os erros semânticos"""
    pass


class UndeclaredVariableError(SemanticError):
    """Quando uma variável é usada sem ser declarada"""
    pass


class DuplicateDeclarationError(SemanticError):
    """Quando uma variável é declarada mais de uma vez"""
    pass


class TypeMismatchError(SemanticError):
    """Quando há um erro de tipo"""
    pass


class InvalidOperationError(SemanticError):
    """Quando uma operação é inválida para os tipos dados"""
    pass


class InvalidArrayAccessError(SemanticError):
    """Quando um array é acessado incorretamente"""
    pass


class InvalidConditionError(SemanticError):
    """Quando uma condição não tem um tipo lógico válido"""
    pass


class UndeclaredLabelError(SemanticError):
    """Quando um label é referenciada sem ser declarada"""
    pass


class DuplicateLabelError(SemanticError):
    """Quando um label é declarada mais de uma vez"""
    pass


class InvalidLoopError(SemanticError):
    """Quando um loop DO contém parâmetros inválidos"""
    pass


# Code Generation Errors

class CodeGenError(CompilerError):
    """Quando o codigo nao pode ser gerado"""
    pass


# Symbol Table Errors

class SymbolTableError(CompilerError):
    """Classe base para todos os erros da symbol table"""
    pass


class SymbolNotFoundError(SymbolTableError):
    """Quando um símbolo não é encontrado na symbol table"""
    pass
