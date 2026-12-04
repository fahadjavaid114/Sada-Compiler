import io
import unittest
from contextlib import redirect_stdout

from sada.compiler import ROOT, compile_source
from sada.parsing_demo import EXAMPLES, LL, RecursiveDescent, first_follow, ll_table, ll_trace, lr_tables, lr_trace
from sada.tac import SadaError


class CompilerTests(unittest.TestCase):
    def compare(self, source, expected, stdin=""):
        optimized = compile_source(source, stdin)
        baseline = compile_source(source, stdin, unoptimized_run=True)
        self.assertIsNone(optimized["runtime_error"])
        self.assertEqual(optimized["output"], expected)
        self.assertEqual(baseline["output"], expected)
        return optimized

    def test_viva_program(self):
        result = self.compare((ROOT / "public/demo.sada").read_text(encoding="utf-8"),
                              "Eligible\nA\n81\n245.5\n0\n", "19\n")
        self.assertIn("AGAR", result["tokens"])
        self.assertIn("switch", result["ast"])
        self.assertIn("getelementptr", result["llvm"])
        self.assertGreater(result["target"]["compare_branch_pairs"], 0)

    def test_optimization_demo(self):
        result = self.compare((ROOT / "examples/optimization.sada").read_text(encoding="utf-8"),
                              "82\n189\n", "19\n")
        stats = result["optimization"]
        self.assertLess(stats["optimized_instructions"], stats["original_instructions"])
        for name in ("constant folding", "constant propagation", "copy propagation",
                     "DAG common subexpressions", "dead assignments", "loop-invariant expressions hoisted"):
            with self.subTest(pass_name=name):
                self.assertGreater(stats["passes"].get(name, 0), 0)
        self.assertLess(result["target"]["estimated_cost"], result["target"]["cost_before_target_peephole"])

    def test_short_circuit_and_recursive_function(self):
        self.compare("""
        kaam adad factorial(adad n) {
            agar (n <= 1) { wapas 1; } warna { wapas n * factorial(n - 1); }
        }
        likho(sach ya (1 / 0 == 1));
        likho(jhoot aur (1 % 0 == 1));
        likho(factorial(5));
        """, "sach\njhoot\n120\n")

    def test_assignments_scopes_and_numeric_semantics(self):
        self.compare("""
        adad x;
        parho(x);
        adad y = x;
        x = 8;
        { adad x = y; likho(x); }
        likho(x);
        likho(y);
        likho(-7 / 3);
        likho(-7 % 3);
        likho(-9223372036854775808 / -1);
        likho(7.5 % 2);
        likho(-0.0);
        """, "12\n8\n12\n-2\n-1\n-9223372036854775808\n1.5\n-0\n", "12\n")

    def test_array_input_and_defaults(self):
        self.compare("""
        matn names[2] = ["Ali"];
        bool checks[2];
        parho(names[1]); parho(checks[0]);
        likho(names[0]); likho(names[1]); likho(checks[0]); likho(checks[1]);
        chuno (names[0]) {
            case "Ali": likho("match");
            default: likho("aur");
        }
        """, "Ali\n Saad \nsach\njhoot\nmatch\n", " Saad \nsach\n")

    def test_diagnostics(self):
        for phase in ("lexical", "syntax", "semantic"):
            source = (ROOT / f"examples/errors/{phase}.sada").read_text(encoding="utf-8")
            with self.subTest(phase=phase), self.assertRaisesRegex(SadaError, phase.title()):
                compile_source(source)
        for source in ("likho(x);", 'adad x = "abc";',
                       "kaam adad x() { likho(1); }",
                       "kaam adad x(adad n) { wapas n; } likho(x());",
                       "chuno (1) { case 1: likho(1); case 1: likho(2); }"):
            with self.subTest(source=source), self.assertRaisesRegex(SadaError, "Semantic"):
                compile_source(source)

    def test_runtime_errors_survive_optimization(self):
        for source, expected in (
            ("adad x[1]; likho(x[2]);", "Array index"),
            ("adad x = 1 / 0;", "Zero"),
            ("jabtak (sach) {}", "steps ki had"),
        ):
            for unoptimized in (False, True):
                result = compile_source(source, unoptimized_run=unoptimized)
                self.assertIn(expected, result["runtime_error"])

    def test_llvm_verifier_if_installed(self):
        try:
            from llvmlite import binding as llvm
        except ImportError:
            self.skipTest("Optional LLVM dependency")
        for source_file in ("public/demo.sada", "examples/optimization.sada"):
            code = (ROOT / source_file).read_text(encoding="utf-8")
            llvm.parse_assembly(compile_source(code, run=False)["llvm"]).verify()


class ParsingTests(unittest.TestCase):
    def test_predictive_parsers(self):
        tokens = "id + id * id".split()
        first, follow = first_follow(LL)
        self.assertEqual(first["E"], {"(", "id"})
        self.assertEqual(follow["E"], {")", "$"})
        self.assertEqual(RecursiveDescent(tokens).parse(), ("+", "id", ("*", "id", "id")))
        with redirect_stdout(io.StringIO()):
            self.assertTrue(ll_trace(LL, ll_table(LL, first, follow), tokens))

    def test_lr_families(self):
        for mode in ("lr0", "slr", "clr", "lalr"):
            original, data = EXAMPLES[mode]
            g, _, action, goto = lr_tables(original, mode)
            with self.subTest(mode=mode), redirect_stdout(io.StringIO()):
                self.assertTrue(all(len(entries) == 1 for entries in action.values()))
                self.assertTrue(lr_trace(g, action, goto, data.split()))
        self.assertTrue(any(len(a) > 1 for a in lr_tables(EXAMPLES["slr"][0], "lr0")[2].values()))
        self.assertTrue(any(len(a) > 1 for a in lr_tables(EXAMPLES["clr"][0], "slr")[2].values()))
        self.assertTrue(any(len(a) > 1 for a in lr_tables(EXAMPLES["lr1-only"][0], "lalr")[2].values()))
