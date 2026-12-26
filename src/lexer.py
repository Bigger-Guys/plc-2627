import ply.lex as lex
import sys

#Reference documentation: https://ply.readthedocs.io/en/latest/ply.html#lex-example

# Python dict with word -> token
reserved = {
    'PROGRAM'  :   'PROGRAM',
    'INTEGER'  :   'INTEGER',
    'REAL'     :   'REAL',
    'DOUBLE': 'DOUBLE',
    'PRECISION': 'PRECISION',
    'COMPLEX': 'COMPLEX',
    'LOGICAL'  :   'LOGICAL',
    'IF'       :   'IF',
    'THEN'     :   'THEN',
    'ELSE'     :   'ELSE',
    'ELSEIF' : 'ELSEIF',
    'ENDIF'    :   'ENDIF',
    'DO'       :   'DO',
    'CONTINUE' :   'CONTINUE',
    'GOTO'     :   'GOTO',
    'READ'     :   'READ',
    'WRITE': 'WRITE',
    'PRINT'    :   'PRINT',
    'END'      :   'END',
    'STOP'     :   'STOP',
    'RETURN'   :   'RETURN',
    'CALL'     :   'CALL',
    'FUNCTION'   : 'FUNCTION',
    'SUBROUTINE' : 'SUBROUTINE',
    'CHARACTER' : 'CHARACTER',
    'PARAMETER' : 'PARAMETER',
    'DIMENSION' : 'DIMENSION',
    'DATA' : 'DATA',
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

    # Strings
    'CONCAT', 'COLON',
    
    #Statement Split
    'NEWLINE',
] + list(reserved.values())

# Arith. and punctuation
t_PLUS = r'\+'
t_MINUS = r'-'
t_DIVIDE = r'/'
t_LPAREN = r'\('
t_RPAREN = r'\)'
t_COMMA = r','
t_ASSIGN = r'='
t_POWER = r'\*\*'
t_TIMES = r'\*'

# Strings
t_CONCAT = r'//'
t_COLON = r':'

# Relational
t_EQ = r'\.[Ee][Qq]\.'
t_NE = r'\.[Nn][Ee]\.'
t_LE = r'\.[Ll][Ee]\.'
t_GE = r'\.[Gg][Ee]\.'
t_LT = r'\.[Ll][Tt]\.'
t_GT = r'\.[Gg][Tt]\.'

# Logic
t_AND = r'\.[Aa][Nn][Dd]\.'
t_OR = r'\.[Oo][Rr]\.'
t_NOT = r'\.[Nn][Oo][Tt]\.'
t_LTRUE = r'\.[Tt][Rr][Uu][Ee]\.'
t_LFALSE = r'\.[Ff][Aa][Ll][Ss][Ee]\.'

# This token rule also account for double precision, since we don't plan to type-check against doubles
def t_REALCONST(t):
    r'''
    (?: \d+\.(?![A-Za-z]+\.)\d*     # 1.5, 1.  (lookahead keeps 1.EQ.2 as INTCONST)
      | \.\d+                       # .5
    ) (?:[EeDd][+-]?\d+)?           # optional exponent
    | \d+[EeDd][+-]?\d+             # 1E5 (exponent required, else it is an INTCONST)
    '''
    # Normalize Fortran 'D' exponent so Python float() can parse it
    t.value = float(t.value.upper().replace('D', 'E'))
    return t

def t_INTCONST(t):
    r'\d+'
    t.value = int(t.value)
    return t

def  t_STRCONST(t):
    r"'(?:''|[^'\n])*'"
    t.value = t.value[1:-1].replace("''", "'")
    return t

def t_ID(t):
    r'[A-Za-z][A-Za-z0-9]*'
    up = t.value.upper() # Accounts for case-insensitive F77
    t.type = reserved.get(up,'ID')    # Check for reserved words
    t.value = up
    return t

def t_NEWLINE(t):
    r'\n+'
    t.lexer.lineno += len(t.value)
    return t

# pass tabs and spaces
t_ignore = ' \t\r'

def t_error(t):
    print(f"lex error: illegal character '{t.value[0]}' in the line {t.lexer.lineno}")
    t.lexer.skip(1)


def preprocessing(source):
    """Strip comment lines, columns 73+, and join continuation lines."""
    parsed = []
    for line in source.splitlines():
        line = line[:72]
        if line.startswith(('C', 'c', '*')) or not line.strip():
            parsed.append('')
        elif len(line) > 5 and line[5] not in ' 0' and parsed:
            # continuation: pad to col 72 (blanks count inside strings), append cols 7-72
            i = max(j for j, l in enumerate(parsed) if l) if any(parsed) else len(parsed) - 1
            parsed[i] = parsed[i].ljust(72) + line[6:]
            parsed.append('')  # keep line count so lineno stays right for later lines
        else:
            parsed.append(line)
    return '\n'.join(parsed) + '\n' # Final \n for last statement

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python lexer.py <file.f>")
        sys.exit(1)

    with open(sys.argv[1], 'r') as f:
        source = f.read()
    # Uses the preprocessing function to ensure the lexer ignores comments from the source and fixed-form.
    # "fixed-form: colunas 1–5 para labels, 6 para continuação, 7–72 para instruções; linhas iniciadas por C ou * como comentário"
    source = preprocessing(source)
    lexer = lex.lex()
    lexer.input(source)

    for tok in lexer:
        print(tok)