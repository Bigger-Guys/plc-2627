import ply.lex as lex
import sys

#Reference documentation: https://ply.readthedocs.io/en/latest/ply.html#lex-example

# Python dict with word -> token
reserved = {
    'PROGRAM'  :   'PROGRAM',
    'INTEGER'  :   'INTEGER',
    'REAL'     :   'REAL',
    'LOGICAL'  :   'LOGICAL',
    'IF'       :   'IF',
    'THEN'     :   'THEN',
    'ELSE'     :   'ELSE',
    'ENDIF'    :   'ENDIF',
    'DO'       :   'DO',
    'CONTINUE' :   'CONTINUE',
    'GOTO'     :   'GOTO',
    'READ'     :   'READ',
    'PRINT'    :   'PRINT',
    'END'      :   'END',
    'STOP'     :   'STOP',
    'RETURN'   :   'RETURN',
    'CALL'     :   'CALL',
    'FUNCTION'   : 'FUNCTION',
    'SUBROUTINE' : 'SUBROUTINE'
}

tokens = [
    'INTCONST',
    'REALCONST',
    'STRCONST',

    # Identifier
    'ID',

    # Arith.
    'PLUS', 'MINUS', 'TIMES', 'DIVIDE', 'POWER',

    # Relational
    'EQ', 'NE', 'LT', 'GT', 'LE', 'GE',

    # Logic
    'AND', 'OR', 'NOT', 'LTRUE', 'LFALSE',

    # Delim.
    'LPAREN', 'RPAREN', 'COMMA', 'ASSIGN',

    #Statement Split
    'NEWLINE',
] + list(reserved.values())

def t_INTCONST(t):
    r'\d+'
    t.value = int(t.value)
    return t

def t_ID(t):
    r'[a-zA-Z_][a-zA-Z_0-9]*'
    up = t.value.upper() # Accounts for case-insensitive F77
    t.type = reserved.get(up,'ID')    # Check for reserved words
    t.value = up
    return t

t_PLUS = r'\+'
t_MINUS = r'-'
t_DIVIDE = r'/'
t_LPAREN = r'\('
t_RPAREN = r'\)'
t_COMMA = r','
t_ASSIGN = r'='

def t_NEWLINE(t):
    r'\n+'
    t.lexer.lineno += len(t.value)
    return t

def parse_comments(source):
    """Remove fixed-form Fortran comment lines."""
    lines = source.splitlines()
    parsed = []

    for line in lines:
        if line.startswith(('C', 'c', '*')):
            parsed.append('')
        else:
            parsed.append(line)

    return '\n'.join(parsed)

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python lexer.py <file.f>")
        sys.exit(1)

    with open(sys.argv[1], 'r') as f:
        source = f.read()

    source = parse_comments(source)
    lexer = lex.lex()
    lexer.input(source)

    for tok in lexer:
        print(tok)