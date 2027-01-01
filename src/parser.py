from ply import yacc

from .ast_nodes import (
    Program,
    Declaration,
    Declarator,
    Variable,
    ArrayVariable,
    Number,
    String,
    Logical,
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
    CallStatement,
    Return,
)
from .errors import ParserError


def nest_do(statements):
    """Mete dentro de cada DO as instrucoes ate ao CONTINUE com o seu label."""

    result = []
    i = 0

    while i < len(statements):
        statement = statements[i]
        i += 1

        inner = (
            statement.statement
            if isinstance(statement, LabelledStatement)
            else statement
        )

        if isinstance(inner, DoLoop) and inner.statements is None:

            for j in range(i, len(statements)):
                end = statements[j]

                if (isinstance(end, LabelledStatement)
                        and end.label == inner.label):
                    break
            else:
                raise ParserError(
                    f"DO {inner.label} sem '{inner.label} CONTINUE' "
                    "no mesmo bloco."
                )

            if not isinstance(end.statement, Continue):
                raise ParserError(
                    f"O DO {inner.label} tem de terminar em CONTINUE."
                )

            inner.statements = nest_do(statements[i:j])
            i = j + 1

        result.append(statement)

    return result

class FortranParser:
    start = "program"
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
        "LABEL", "CALL", "RETURN",
    )


#--------------------------------------------------------------------PROGRAM / END COMBINATION --------------------------------------


    def p_program(self, p):
        "program : PROGRAM IDENTIFIER declaration_list statement_list END"

        p[0] = Program(
            name=p[2],
            declarations=p[3],
            statements=nest_do(p[4]),
        )

    def p_declaration_list_empty(self, p):
        "declaration_list : empty"
        p[0] = []

    def p_declaration_list_add(self, p):
        "declaration_list : declaration_list declaration"
        p[0] = p[1] + [p[2]]


#----------------------------------------------------------------------------------------------------------------------

#----------------------------------------------------------------DECLARATION / DECLARATOR --------------------------------------
    
    def p_type_spec(self, p):
        """
        type_spec : INTEGER
                  | REAL
                  | LOGICAL
        """
        p[0] = p.slice[1].type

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
#----------------------------------------List of statements / statement list ------------------------------------------------------------- 
    def p_statement_list_empty(self, p):
        "statement_list : empty"
        p[0] = []

    def p_statement_list_add(self, p):
        "statement_list : statement_list statement"
        p[0] = p[1] + [p[2]]

#----------------------------------------instructions / statements -------------------------------------------------------------------

    def p_statement(self, p):
        """
        statement : non_continue_statement
                  | CONTINUE
                  | labelled_statement
                  | labelled_continue
        """

        if len(p) == 2 and p.slice[1].type == "CONTINUE":
            p[0] = Continue()
        else:
            p[0] = p[1]

    def p_non_continue_statement(self, p):
        """
        non_continue_statement : simple_statement
                               | if_statement
                               | do_statement
        """
        p[0] = p[1]

    # Instrucoes que podem aparecer num IF de uma linha
    def p_simple_statement(self, p):
        """
        simple_statement : assignment
                         | goto_statement
                         | read_statement
                         | print_statement
                         | call_statement
                         | return_statement
        """
        p[0] = p[1]

    def p_labelled_statement(self, p):
        "labelled_statement : LABEL non_continue_statement"

        p[0] = LabelledStatement(
            label=int(p[1]),
            statement=p[2],
        )

    def p_labelled_continue(self, p):
        "labelled_continue : LABEL CONTINUE"

        p[0] = LabelledStatement(
            label=int(p[1]),
            statement=Continue(),
        )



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
            true_statements=nest_do(p[6]),
            false_statements=None,
        )

    def p_if_with_else(self, p):
        "if_statement : IF LPAREN expression RPAREN THEN statement_list ELSE statement_list ENDIF"

        p[0] = IfStatement(
            condition=p[3],
            true_statements=nest_do(p[6]),
            false_statements=nest_do(p[8]),
        )

    def p_if_logical(self, p):
        """
        if_statement : IF LPAREN expression RPAREN simple_statement
                     | IF LPAREN expression RPAREN CONTINUE
        """
        statement = p[5]

        if p.slice[5].type == "CONTINUE":
            statement = Continue()

        p[0] = IfStatement(condition=p[3], true_statements=[statement])


    # --------------------------------------------------------Ciclos DO com label de terminacao

    # O corpo e preenchido depois, por nest_do. Assim pode haver
    # "15 CONTINUE" dentro do ciclo sem confundir com o fim do ciclo.
    def p_do_statement(self, p):
        "do_statement : DO LABEL IDENTIFIER EQUALS expression COMMA expression do_step_opt"

        p[0] = DoLoop(
            label=int(p[2]),
            variable=Variable(name=p[3]),
            start=p[5],
            end=p[7],
            step=p[8],
            statements=None,
        )

    def p_do_step_empty(self, p):
        "do_step_opt : empty"
        p[0] = None

    def p_do_step_value(self, p):
        "do_step_opt : COMMA expression"
        p[0] = p[2]


    # --------------------------------------------------------GOTO

    def p_goto_statement(self, p):
        "goto_statement : GOTO LABEL"

        p[0] = Goto(
            label=int(p[2]),
        )


    # --------------------------------------------------------READ

    def p_read_statement(self, p):
        "read_statement : READ TIMES COMMA variable_list"

        p[0] = Read(
            variables=p[4],
        )

    def p_variable_list_one(self, p):
        "variable_list : variable"
        p[0] = [p[1]]

    def p_variable_list_more(self, p):
        "variable_list : variable_list COMMA variable"
        p[0] = p[1] + [p[3]]


    # --------------------------------------------------------PRINT

    def p_print_statement(self, p):
        "print_statement : PRINT TIMES COMMA print_items"

        p[0] = Print(
            expressions=p[4],
        )

    def p_print_items_one(self, p):
        "print_items : print_item"
        p[0] = [p[1]]

    def p_print_items_more(self, p):
        "print_items : print_items COMMA print_item"
        p[0] = p[1] + [p[3]]

    def p_print_item_expression(self, p):
        "print_item : expression"
        p[0] = p[1]

    def p_print_item_string(self, p):
        "print_item : STRING_LITERAL"

        p[0] = String(
            value=p[1],
        )


    # --------------------------------------------------------CALL / RETURN

    def p_call_without_args(self, p):
        """
        call_statement : CALL IDENTIFIER
                       | CALL IDENTIFIER LPAREN RPAREN
        """
        p[0] = CallStatement(subroutine_name=p[2], arguments=[])

    def p_call_with_args(self, p):
        "call_statement : CALL IDENTIFIER LPAREN argument_list RPAREN"
        p[0] = CallStatement(subroutine_name=p[2], arguments=p[4])

    def p_argument_list_one(self, p):
        "argument_list : expression"
        p[0] = [p[1]]

    def p_argument_list_more(self, p):
        "argument_list : argument_list COMMA expression"
        p[0] = p[1] + [p[3]]

    def p_return_statement(self, p):
        "return_statement : RETURN"
        p[0] = Return()


    # --------------------------------------------------------Variaveis e acessos a arrays

    def p_variable_simple(self, p):
        "variable : IDENTIFIER"

        p[0] = Variable(
            name=p[1],
        )

    def p_variable_array(self, p):
        "variable : IDENTIFIER LPAREN expression RPAREN"

        p[0] = ArrayVariable(
            name=p[1],
            index=p[3],
        )

    # --------------------------------------------------------
    # Expressoes: um nivel por prioridade (da mais fraca
    # para a mais forte)
    # --------------------------------------------------------

    def p_expression_or(self, p):
        """
        expression : expression OR and_expr
                   | and_expr
        """
        if len(p) == 2:
            p[0] = p[1]
        else:
            p[0] = BinaryOp(
                operator=p.slice[2].type,
                left=p[1],
                right=p[3],
            )


    def p_and_expr(self, p):
        """
        and_expr : and_expr AND not_expr
                 | not_expr
        """
        if len(p) == 2:
            p[0] = p[1]
        else:
            p[0] = BinaryOp(
                operator=p.slice[2].type,
                left=p[1],
                right=p[3],
            )


    def p_not_expr(self, p):
        """
        not_expr : NOT not_expr
                 | rel_expr
        """
        if len(p) == 2:
            p[0] = p[1]
        else:
            p[0] = UnaryOp(
                operator=p.slice[1].type,
                operand=p[2],
            )


    def p_rel_expr(self, p):
        """
        rel_expr : arith EQ arith
                 | arith NE arith
                 | arith LT arith
                 | arith LE arith
                 | arith GT arith
                 | arith GE arith
                 | arith
        """
        if len(p) == 2:
            p[0] = p[1]
        else:
            p[0] = BinaryOp(
                operator=p.slice[2].type,
                left=p[1],
                right=p[3],
            )


    def p_arith_binary(self, p):
        """
        arith : arith ADD term
              | arith MINUS term
              | term
        """
        if len(p) == 2:
            p[0] = p[1]
        else:
            p[0] = BinaryOp(
                operator=p.slice[2].type,
                left=p[1],
                right=p[3],
            )


    def p_arith_sign(self, p):
        """
        arith : ADD term
              | MINUS term
        """
        p[0] = UnaryOp(
            operator=p.slice[1].type,
            operand=p[2],
        )


    def p_term(self, p):
        """
        term : term TIMES factor
             | term DIVIDE factor
             | factor
        """
        if len(p) == 2:
            p[0] = p[1]
        else:
            p[0] = BinaryOp(
                operator=p.slice[2].type,
                left=p[1],
                right=p[3],
            )


    def p_factor(self, p):
        """
        factor : primary POWER factor
               | primary
        """
        if len(p) == 2:
            p[0] = p[1]
        else:
            p[0] = BinaryOp(
                operator=p.slice[2].type,
                left=p[1],
                right=p[3],
            )



    # --------------------------------------------------------Expressoes: literais e variaveis

    def p_expression_integer(self, p):
        "primary : INTEGER_LITERAL"

        p[0] = Number(
            value=p[1],
            number_type="INTEGER",
        )

    def p_expression_real(self, p):
        "primary : REAL_LITERAL"

        p[0] = Number(
            value=p[1],
            number_type="REAL",
        )

    def p_expression_true(self, p):
        "primary : TRUE"

        p[0] = Logical(
            value=True,
        )

    def p_expression_false(self, p):
        "primary : FALSE"

        p[0] = Logical(
            value=False,
        )

    def p_expression_variable(self, p):
        "primary : variable"
        p[0] = p[1]

    def p_expression_parentheses(self, p):
        "primary : LPAREN expression RPAREN"
        p[0] = p[2]

    # --------------------------------------------------------
    # Chamadas intrinsecas com dois argumentos (ex.: MOD)
    # --------------------------------------------------------

    def p_expression_function_call(self, p):
        "primary : IDENTIFIER LPAREN expression COMMA expression RPAREN"

        p[0] = FunctionCall(
            function_name=p[1],
            arguments=[p[3], p[5]],
        )

    # --------------------------------------------------------
    # Regra vazia
    # --------------------------------------------------------

    def p_empty(self, p):
        "empty :"
        p[0] = None

    # --------------------------------------------------------
    # Erros sintaticos
    # --------------------------------------------------------

    def p_error(self, p):
        if p is None:
            raise ParserError(
                "Erro sintatico: fim inesperado do ficheiro."
            )

        raise ParserError(
            f"Erro sintatico na linha {p.lineno}: "
            f"token inesperado {p.type} ({p.value!r})."
        )


def build_parser():
    grammar = FortranParser()

    return yacc.yacc(
        module=grammar,
        start=grammar.start,
        debug=False,
        write_tables=False,
    )