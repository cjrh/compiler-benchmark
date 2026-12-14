"""Check that generic adapters preserve arithmetic and instantiate 64-bit types."""

import argparse
import unittest
from unittest.mock import patch

from cbench_pkg.generation import generate_test_program_source
from cbench_pkg.types import lang_support


class GenericSourceTests(unittest.TestCase):
    def source(self, lang):
        with patch('cbench_pkg.types.RANDOMIZE_FLAG', False):
            return generate_test_program_source(
                lang_support(lang), argparse.Namespace(function_count=2, function_depth=2), True,
            )

    def test_go_type_parameters(self):
        source = self.source('Go')
        self.assertIn('func add_int64_n1[T ~int64](x T) T', source)
        self.assertIn('x + add_int64_n1_h0(x) + 1', source)
        self.assertIn('add_int64_n1[int64](1)', source)

    def test_rust_constants(self):
        source = self.source('Rust')
        self.assertIn('Copy + Add<Output = T> + From<i32>', source)
        self.assertIn('x + T::from(1)', source)
        self.assertIn('x + add_i64_n1_h0(x) + T::from(1)', source)

    def test_cxx_explicit_long(self):
        source = self.source('C++')
        self.assertIn('template<typename T>', source)
        self.assertIn('add_long_n1<long>(1)', source)


if __name__ == '__main__':
    unittest.main()
