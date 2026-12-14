"""Plenty's native Cranelift backend, with compilation caches disabled."""

from ..compiler import benchmark_compiler_op, out_binary
from ..types import (
    Exec, FileExt, Lang, LangSupport, TypeName, function_name,
    make_func_emitter, register_language,
)
from ..version import get_compiler_version, resolve_compiler_path


def bm_Plenty(results, code_paths, args, op, templated):
    cexe = resolve_compiler_path(args, 'Plenty', 'plenty')
    if not cexe:
        return
    modes = {'check': '--check', 'compile': '--emit-object', 'build': '--compile'}
    if op not in modes:
        return
    output = [] if op == 'check' else [
        '-o', out_binary('Plenty') if op == 'build' else 'main.o',
    ]
    benchmark_compiler_op(
        code_paths, out_flag_and_exe=output, cexe=cexe,
        exec_cmd=(op == 'build'), cexe_flags=['--no-cache', modes[op]],
        args=args, op=op, compiler_version=get_compiler_version(cexe),
        lang='Plenty', templated=templated, results=results,
    )


register_language(LangSupport(
    name=Lang('Plenty'), exes=[Exec('plenty')],
    extension=FileExt('plenty'), int_type=TypeName('i64'),
    runners=[bm_Plenty], ops=('check', 'compile', 'build'),
    templated_variants=(False, True),
    # Plenty's single-file CLI requires the input before the output option.
    build_cmd=lambda exe, flags, output, src: [exe, *flags, src, *output],
    func_emitter=make_func_emitter(
        define=lambda name, typ, expr, t: (
            f'def {name}[T: IntType](x: T) -> T:\n    unchecked:\n        {expr}\n' if t
            else f'def {name}(x: {typ}) -> {typ}:\n    unchecked:\n        {expr}\n'),
        chain=lambda typ, t, prev, c: (
            f'x + {prev}[T](x) + {c}' if t else f'x + {prev}(x) + {c}'),
    ),
    main_header=lambda types, t: 'def main() -> i32:\n',
    var_decl=lambda typ, t: f'    mut {typ}_sum: {typ} = 0\n    unchecked:\n',
    call=lambda i, typ, t: (
        f'        {typ}_sum += {function_name(typ, i)}[{typ}]({i})' if t
        else f'        {typ}_sum += {function_name(typ, i)}({i})'),
    call_terminator='',
    # Keep the result observable without overflowing Plenty's checked i32 cast.
    postfix=lambda types: f'    i32({types[0]}_sum % 256)\n',
))
