from ply import yacc

from .ast_nodes import (

)

class FortranParser:

    # Tokens que temos que rever com o caio
    tokens = (
        "PROGRAM", "END",
        "INTEGER", "REAL", "LOGICAL",
        "IF", "THEN", "ELSE", "ENDIF",
        "DO", "CONTINUE", "GOTO",
        "READ", "PRINT",
        "IDENTIFIER",
        "INTEGER_LITERAL", "REAL_LITERAL", "STRING_LITERAL",
        "TRUE", "FALSE",
        "ADD", "MINUS", "TIMES", "DIVIDE", "POWER",
        "EQ", "NE", "LT", "LE", "GT", "GE",
        "AND", "OR", "NOT",
        "LPAREN", "RPAREN", "COMMA", "EQUALS",
        "LABEL",
    )



