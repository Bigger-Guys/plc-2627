"""Analisador sintatico (ply.yacc). A gramatica e orientada a linhas (NEWLINE)."""

from ply import yacc

from .ast_nodes import (
    Program, Declaration, Declarator, Variable, ArrayVariable,
    Number, String, Logical, BinaryOp, UnaryOp, FunctionCall,
    Assignment, IfStatement, DoLoop, Goto, Continue, LabelledStatement,
    Read, Print, CallStatement, Return,
)
from .errors import ParserError
from .lexer import tokens, build_lexer, preprocessing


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
    tokens = tokens          # a lista de tokens e a do lexer

    # ---------------------------------------------------------
    # PROGRAMA: uma instrucao por linha
    # ---------------------------------------------------------

    def p_program(self, p):
        "program : newline_opt PROGRAM ID NEWLINE declarations statements END newline_opt"
        p[0] = Program(name=p[3], declarations=p[5], statements=nest_do(p[6]))

    def p_newline_opt(self, p):
        """
        newline_opt : NEWLINE
                    | empty
        """

    def p_declarations(self, p):
        """
        declarations : empty
                     | declarations declaration NEWLINE
        """
        p[0] = [] if len(p) == 2 else p[1] + [p[2]]

    def p_statements(self, p):
        """
        statements : empty
                   | statements line
        """
        p[0] = [] if len(p) == 2 else p[1] + [p[2]]

    # Um inteiro no inicio da linha e um label
    def p_line(self, p):
        "line : statement NEWLINE"
        p[0] = p[1]

    def p_line_labelled(self, p):
        "line : INTCONST statement NEWLINE"
        p[0] = LabelledStatement(label=p[1], statement=p[2])

    def p_statement(self, p):
        """
        statement : simple_statement
                  | continue_statement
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

    def p_continue_statement(self, p):
        "continue_statement : CONTINUE"
        p[0] = Continue()

    # ---------------------------------------------------------
    # DECLARACOES
    # ---------------------------------------------------------

    def p_type_spec(self, p):
        """
        type_spec : INTEGER
                  | REAL
                  | LOGICAL
        """
        p[0] = p.slice[1].type

    def p_declaration(self, p):
        "declaration : type_spec declarator_list"
        p[0] = Declaration(var_type=p[1], variables=p[2])

    def p_declarator_list(self, p):
        """
        declarator_list : declarator
                        | declarator_list COMMA declarator
        """
        p[0] = [p[1]] if len(p) == 2 else p[1] + [p[3]]

    def p_declarator_simple(self, p):
        "declarator : ID"
        p[0] = Declarator(name=p[1])

    def p_declarator_array(self, p):
        "declarator : ID LPAREN expression RPAREN"
        p[0] = Declarator(name=p[1], dimensions=[p[3]])

    # ---------------------------------------------------------
    # IF
    # ---------------------------------------------------------

    def p_if_block(self, p):
        "if_statement : IF LPAREN expression RPAREN THEN NEWLINE statements else_part"
        p[0] = IfStatement(p[3], nest_do(p[7]), p[8])

    def p_if_logical(self, p):
        """
        if_statement : IF LPAREN expression RPAREN simple_statement
                     | IF LPAREN expression RPAREN continue_statement
        """
        p[0] = IfStatement(p[3], [p[5]])

    # else_part devolve a lista do ramo falso (ou None)
    def p_else_none(self, p):
        "else_part : end_if"
        p[0] = None

    def p_else(self, p):
        "else_part : ELSE NEWLINE statements end_if"
        p[0] = nest_do(p[3])

    # ELSE IF e um IF dentro do ramo falso, com um so ENDIF
    def p_else_if(self, p):
        "else_part : else_if LPAREN expression RPAREN THEN NEWLINE statements else_part"
        p[0] = [IfStatement(p[3], nest_do(p[7]), p[8])]

    def p_else_if_keyword(self, p):
        """
        else_if : ELSEIF
                | ELSE IF
        """

    def p_end_if(self, p):
        """
        end_if : ENDIF
               | END IF
        """

    # ---------------------------------------------------------
    # DO e GOTO
    # ---------------------------------------------------------

    # O corpo e preenchido depois, por nest_do.
    def p_do_statement(self, p):
        "do_statement : DO INTCONST ID ASSIGN expression COMMA expression do_step_opt"
        p[0] = DoLoop(
            label=p[2],
            variable=Variable(name=p[3]),
            start=p[5],
            end=p[7],
            step=p[8],
            statements=None,
        )

    def p_do_step_opt(self, p):
        """
        do_step_opt : empty
                    | COMMA expression
        """
        p[0] = None if len(p) == 2 else p[2]

    def p_goto_statement(self, p):
        "goto_statement : GOTO INTCONST"
        p[0] = Goto(label=p[2])

    # ---------------------------------------------------------
    # ATRIBUICAO, I/O, CALL, RETURN
    # ---------------------------------------------------------

    def p_assignment(self, p):
        "assignment : variable ASSIGN expression"
        p[0] = Assignment(variable=p[1], expression=p[3])

    def p_read_statement(self, p):
        "read_statement : READ TIMES COMMA variable_list"
        p[0] = Read(variables=p[4])

    def p_variable_list(self, p):
        """
        variable_list : variable
                      | variable_list COMMA variable
        """
        p[0] = [p[1]] if len(p) == 2 else p[1] + [p[3]]

    def p_print_statement(self, p):
        "print_statement : PRINT TIMES COMMA print_items"
        p[0] = Print(expressions=p[4])

    def p_print_items(self, p):
        """
        print_items : print_item
                    | print_items COMMA print_item
        """
        p[0] = [p[1]] if len(p) == 2 else p[1] + [p[3]]

    def p_print_item_expression(self, p):
        "print_item : expression"
        p[0] = p[1]

    def p_print_item_string(self, p):
        "print_item : STRCONST"
        p[0] = String(value=p[1])

    def p_call_without_args(self, p):
        """
        call_statement : CALL ID
                       | CALL ID LPAREN RPAREN
        """
        p[0] = CallStatement(subroutine_name=p[2], arguments=[])

    def p_call_with_args(self, p):
        "call_statement : CALL ID LPAREN argument_list RPAREN"
        p[0] = CallStatement(subroutine_name=p[2], arguments=p[4])

    def p_argument_list(self, p):
        """
        argument_list : expression
                      | argument_list COMMA expression
        """
        p[0] = [p[1]] if len(p) == 2 else p[1] + [p[3]]

    def p_return_statement(self, p):
        "return_statement : RETURN"
        p[0] = Return()

    # ---------------------------------------------------------
    # VARIAVEIS E EXPRESSOES (da prioridade mais fraca para a mais forte)
    # ---------------------------------------------------------

    def p_variable_simple(self, p):
        "variable : ID"
        p[0] = Variable(name=p[1])

    def p_variable_array(self, p):
        "variable : ID LPAREN expression RPAREN"
        p[0] = ArrayVariable(name=p[1], index=p[3])

    def _binary(self, p):
        if len(p) == 2:
            p[0] = p[1]
        else:
            p[0] = BinaryOp(left=p[1], operator=p.slice[2].type, right=p[3])

    def p_expression_or(self, p):
        """
        expression : expression OR and_expr
                   | and_expr
        """
        self._binary(p)

    def p_and_expr(self, p):
        """
        and_expr : and_expr AND not_expr
                 | not_expr
        """
        self._binary(p)

    def p_not_expr(self, p):
        """
        not_expr : NOT not_expr
                 | rel_expr
        """
        if len(p) == 2:
            p[0] = p[1]
        else:
            p[0] = UnaryOp(operator="NOT", operand=p[2])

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
        self._binary(p)

    def p_arith_binary(self, p):
        """
        arith : arith PLUS term
              | arith MINUS term
              | term
        """
        self._binary(p)

    def p_arith_sign(self, p):
        """
        arith : PLUS term
              | MINUS term
        """
        p[0] = UnaryOp(operator=p.slice[1].type, operand=p[2])

    def p_term(self, p):
        """
        term : term TIMES factor
             | term DIVIDE factor
             | factor
        """
        self._binary(p)

    def p_factor(self, p):
        """
        factor : primary POWER factor
               | primary
        """
        self._binary(p)

    def p_primary_integer(self, p):
        "primary : INTCONST"
        p[0] = Number(value=p[1], number_type="INTEGER")

    def p_primary_real(self, p):
        "primary : REALCONST"
        p[0] = Number(value=p[1], number_type="REAL")

    def p_primary_logical(self, p):
        """
        primary : LTRUE
                | LFALSE
        """
        p[0] = Logical(value=p.slice[1].type == "LTRUE")

    def p_primary_variable(self, p):
        "primary : variable"
        p[0] = p[1]

    def p_primary_parentheses(self, p):
        "primary : LPAREN expression RPAREN"
        p[0] = p[2]

    # Intrinsecas com dois argumentos (MOD)
    def p_primary_function_call(self, p):
        "primary : ID LPAREN expression COMMA expression RPAREN"
        p[0] = FunctionCall(function_name=p[1], arguments=[p[3], p[5]])

    def p_empty(self, p):
        "empty :"
        p[0] = None

    # ---------------------------------------------------------
    # ERROS
    # ---------------------------------------------------------

    def p_error(self, p):
        if p is None:
            raise ParserError("Erro sintatico: fim inesperado do ficheiro.")

        lines = p.lexer.lexdata.split("\n")
        found = "fim de linha" if p.type == "NEWLINE" else repr(p.value)

        raise ParserError(
            f"Erro sintatico na linha {p.lineno}: {found} inesperado\n"
            f"    {lines[p.lineno - 1].strip()}"
        )


def build_parser():
    grammar = FortranParser()

    # NullLogger: o lexer tem tokens que a gramatica ainda nao usa
    return yacc.yacc(
        module=grammar,
        start=grammar.start,
        debug=False,
        write_tables=False,
        errorlog=yacc.NullLogger(),
    )


def parse_source(source):
    """Codigo Fortran -> AST (pre-processamento, lexer e parser)."""

    lexer = build_lexer()
    ast = build_parser().parse(preprocessing(source), lexer=lexer)

    if lexer.errors:
        raise ParserError(f"{lexer.errors} erro(s) lexico(s).")

    return ast
