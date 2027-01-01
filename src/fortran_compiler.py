"""Compilador de Fortran 77 para a maquina virtual EWVM.

Uso: python fortran_compiler.py [-o saida.vm] [--ir] [-O] programa.f
"""

import argparse
import sys
from pathlib import Path

# Permite correr este ficheiro diretamente: os modulos do compilador usam
# imports relativos, por isso tem de ser carregados como pacote "src".
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.codegen import CodeGenerator
from src.errors import CompilerError
from src.parser import parse_source
from src.semantic import SemanticAnalyzer


def format_tree(node, indent=0):
    """Representacao textual da AST (a representacao intermedia atual)."""

    pad = "  " * indent
    lines = [f"{pad}{type(node).__name__}"]

    for name, value in vars(node).items():

        if isinstance(value, list):
            lines.append(f"{pad}  {name}:")

            for item in value:
                lines.append(format_tree(item, indent + 2))

        elif hasattr(value, "__dict__"):
            lines.append(f"{pad}  {name}:")
            lines.append(format_tree(value, indent + 2))

        else:
            lines.append(f"{pad}  {name}: {value!r}")

    return "\n".join(lines)


def compile_source(source, show_ir=False, optimize=False):
    """Codigo Fortran -> codigo EWVM. Lanca CompilerError se falhar."""

    ast = parse_source(source)
    SemanticAnalyzer().analyze(ast)

    if optimize:
        # Ponto de entrada para ir/optimizer.py: ast = optimizar(ast)
        print("aviso: -O ainda nao faz otimizacoes.", file=sys.stderr)

    if show_ir:
        print(format_tree(ast))

    return CodeGenerator().generate(ast)


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(
        prog="fortran_compiler.py",
        description="Compilador de Fortran 77 para a EWVM.",
    )
    parser.add_argument("source", type=Path, help="programa Fortran (.f)")
    parser.add_argument(
        "-o", dest="output", type=Path,
        help="ficheiro .vm a gerar (por omissao: mesmo nome com .vm)",
    )
    parser.add_argument(
        "--ir", action="store_true",
        help="mostra a representacao intermedia (AST)",
    )
    parser.add_argument(
        "-O", dest="optimize", action="store_true",
        help="ativa as otimizacoes (ainda nao implementadas)",
    )
    return parser.parse_args(argv)


def fail(message):
    print(f"erro: {message}", file=sys.stderr)
    return 1


def main(argv=None):
    args = parse_arguments(argv)
    output = args.output or args.source.with_suffix(".vm")

    if output.resolve() == args.source.resolve():
        return fail("o ficheiro de saida e igual ao de entrada.")

    try:
        source = args.source.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return fail(f"'{args.source}' nao esta em UTF-8.")
    except OSError as error:
        return fail(f"nao foi possivel ler '{args.source}': {error.strerror}")

    try:
        code = compile_source(source, args.ir, args.optimize)
    except CompilerError as error:
        return fail(error)

    try:
        output.write_text(code, encoding="utf-8")
    except OSError as error:
        return fail(f"nao foi possivel escrever '{output}': {error.strerror}")

    print(f"Codigo gerado em {output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
