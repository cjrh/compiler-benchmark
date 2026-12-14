"""Rust adapter uses the selected executable, not global rustup changes."""

import argparse
import unittest
from unittest.mock import patch

from cbench_pkg.lang import rust


class RustTests(unittest.TestCase):
    def test_selected_compiler(self):
        args = argparse.Namespace(language_exes={'Rust': ['rustc']})
        for op, expected in [('check', ['--emit=metadata']), ('build', [])]:
            with self.subTest(op=op), \
                    patch.object(rust, 'resolve_compiler_path', return_value='/local/rustc') as resolve, \
                    patch.object(rust, 'get_compiler_version', return_value='1.99.0') as version, \
                    patch.object(rust, 'benchmark_compiler_op') as benchmark:
                rust.bm_Rust({}, {}, args, op, False)
                resolve.assert_called_once_with(args, 'Rust', 'rustc')
                version.assert_called_once_with('/local/rustc')
                benchmark.assert_called_once()
                self.assertEqual(benchmark.call_args.kwargs['cexe'], '/local/rustc')
                self.assertEqual(benchmark.call_args.kwargs['cexe_flags'], expected)


if __name__ == '__main__':
    unittest.main()
