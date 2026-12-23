from ply import yacc

from .ast_nodes import (
    Program,
    Declaration,
    Declarator,
    Variable,
    ArrayVariable,
    Number,
    String,
    Boolean,
    BinaryOp,
    UnaryOp,
    FunctionCall,
    Assignment,
    IfStatement,
    DoLoop,
    Goto,
    Continue,
    LabelledStatement,
    Read,
    Print,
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


#--------------------------------------------------------------------PROGRAM / END COMBINATION --------------------------------------


    def p_program(self, p):
        "program : PROGRAM IDENTIFIER program_items END"

        declarations, statements = p[3]

        p[0] = Program(
            name=p[2],
            declarations=declarations,
            statements=statements,
        )

    def p_program_items_empty(self, p):
        "program_items : empty"
        p[0] = ([], [])

    def p_program_items_add(self, p):
        "program_items : program_items program_item"

        declarations, statements = p[1]
        new_declarations, new_statements = p[2]

        p[0] = (
            declarations + new_declarations,
            statements + new_statements,
        )

    def p_program_item_declaration(self, p):
        "program_item : declaration"
        p[0] = ([p[1]], [])

    def p_program_item_statement(self, p):
        "program_item : statement"
        p[0] = ([], [p[1]])


#----------------------------------------------------------------------------------------------------------------------

#----------------------------------------------------------------DECLARATION / DECLARATOR --------------------------------------
    
    def p_type_spec(self, p):
        """
        type_spec : INTEGER
                  | REAL
                  | LOGICAL
        """
        p[0] = p[1]

    def p_declaration(self, p):
        "declaration : type_spec declarator_list"

        p[0] = Declaration(
            var_type=p[1],
            variables=p[2],
        )

    def p_declarator_list_one(self, p):
        "declarator_list : declarator"
        p[0] = [p[1]]

    def p_declarator_list_more(self, p):
        "declarator_list : declarator_list COMMA declarator"
        p[0] = p[1] + [p[3]]

    def p_declarator_simple(self, p):
        "declarator : IDENTIFIER"

        p[0] = Declarator(
            name=p[1],
            dimensions=None,
        )

    def p_declarator_array(self, p):
        "declarator : IDENTIFIER LPAREN expression RPAREN"

        p[0] = Declarator(
            name=p[1],
            dimensions=[p[3]],
        )

#---------------------------------------------------------------------------------------------------------------------------------------
#push lower to make is organized and readable
#--------------------------------------------------------assignment / if / else / endif --------------------------------------

    def p_assignment(self, p):
        "assignment : variable EQUALS expression"

        p[0] = Assignment(
            variable=p[1],
            expression=p[3],
        )



    def p_if_without_else(self, p):
        "if_statement : IF LPAREN expression RPAREN THEN statement_list ENDIF"

        p[0] = IfStatement(
            condition=p[3],
            true_statements=p[6],
            false_statements=None,
        )

    def p_if_with_else(self, p):
        "if_statement : IF LPAREN expression RPAREN THEN statement_list ELSE statement_list ENDIF"

        p[0] = IfStatement(
            condition=p[3],
            true_statements=p[6],
            false_statements=p[8],
        )