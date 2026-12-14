"""Run with: python -m unittest discover -s tests."""

import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from cbench_pkg.generation import generate_test_program_source
from cbench_pkg.lang import plenty
from cbench_pkg.types import lang_support


class PlentyTests(unittest.TestCase):
    def test_generated_source(self):
        args = argparse.Namespace(function_count=2, function_depth=2)
        with patch('cbench_pkg.types.RANDOMIZE_FLAG', False):
            source = generate_test_program_source(lang_support('Plenty'), args, False)
        self.assertIn('def add_i64_n0_h0(x: i64) -> i64:\n    unchecked:\n        x + 0\n', source)
        self.assertIn('x + add_i64_n1_h0(x) + 1', source)
        self.assertIn('mut i64_sum: i64 = 0\n    unchecked:\n        i64_sum +=', source)
        self.assertTrue(source.endswith('    i32(i64_sum % 256)\n'))
        self.assertNotIn(';', source)

    def test_generic_source(self):
        args = argparse.Namespace(function_count=2, function_depth=2)
        with patch('cbench_pkg.types.RANDOMIZE_FLAG', False):
            source = generate_test_program_source(lang_support('Plenty'), args, True)
        self.assertIn('def add_i64_n0_h0[T: IntType](x: T) -> T:\n    unchecked:\n        x + 0', source)
        self.assertIn('x + add_i64_n1_h0[T](x) + 1', source)
        self.assertIn('i64_sum += add_i64_n1[i64](1)', source)

    def test_command_order(self):
        spec = lang_support('Plenty')
        self.assertEqual(
            spec.build_cmd('plenty', ['--no-cache', '--compile'], ['-o', 'main'], 'main.plenty'),
            ['plenty', '--no-cache', '--compile', 'main.plenty', '-o', 'main'],
        )

    def test_operation_flags(self):
        for op, mode in [('check', '--check'), ('compile', '--emit-object'), ('build', '--compile')]:
            with self.subTest(op=op), \
                    patch.object(plenty, 'resolve_compiler_path', return_value='/release/plenty'), \
                    patch.object(plenty, 'get_compiler_version', return_value='0.2.4'), \
                    patch.object(plenty, 'benchmark_compiler_op') as benchmark:
                plenty.bm_Plenty({}, {}, argparse.Namespace(), op, False)
                flags = benchmark.call_args.kwargs
                self.assertEqual(flags['cexe_flags'], ['--no-cache', mode])
                self.assertEqual(flags['exec_cmd'], op == 'build')
                self.assertEqual(flags['out_flag_and_exe'], {
                    'check': [], 'compile': ['-o', 'main.o'], 'build': ['-o', 'main'],
                }[op])

    @unittest.skipUnless(os.environ.get('PLENTY_TEST_COMPILER'), 'set PLENTY_TEST_COMPILER for native smoke test')
    def test_native_result(self):
        compiler = os.environ['PLENTY_TEST_COMPILER']
        args = argparse.Namespace(function_count=2, function_depth=2)
        for templated in (False, True):
            with self.subTest(templated=templated), \
                    patch('cbench_pkg.types.RANDOMIZE_FLAG', False):
                source = generate_test_program_source(lang_support('Plenty'), args, templated)
                with tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / 'test.plenty'
                    path.write_text(source)
                    binary = Path(directory) / 'main'
                    for mode, output in [('--check', []), ('--emit-object', ['-o', str(binary) + '.o']),
                                         ('--compile', ['-o', str(binary)])]:
                        subprocess.run([compiler, '--no-cache', mode, str(path), *output],
                                       check=True, capture_output=True, timeout=30)
                    # Both variants: chain 0 gives 0; chain 1 gives 1 + (1 + 1) + 1 = 4.
                    self.assertEqual(subprocess.run([str(binary)], timeout=10).returncode, 4)


if __name__ == '__main__':
    unittest.main()
