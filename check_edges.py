"""Independent checks for the six-stage processor. Run python check_edges.py."""
import io
import unittest
from contextlib import redirect_stdout

from cpu import AOK, HLT, ADR, INS, RAX, RBX, RSP, Y86Simulator


def run_bytes(code, registers=None, data=None, size=512):
    cpu = Y86Simulator(mem_size=size)
    cpu.load_program(io.StringIO(f"0x000: {code} | test\n"))
    cpu.REG.update(registers or {})
    for addr, word in (data or {}).items():
        cpu.write_mem(addr, 8, word)
    with redirect_stdout(io.StringIO()):
        cpu.run()
    return cpu


class EdgeTests(unittest.TestCase):
    def test_load(self):
        cpu = run_bytes("5003080000000000000000", {RBX: 0x100}, {0x108: 42})
        self.assertEqual((cpu.REG[RAX], cpu.REG[RBX], cpu.PC), (42, 0x100, 10))

    def test_store(self):
        cpu = run_bytes("4003080000000000000000", {RBX: 0x100, RAX: 42})
        self.assertEqual(cpu.read_mem(0x108, 8), 42)

    def test_push_rsp_stores_old_value(self):
        cpu = run_bytes("a04f00", {RSP: 0x100})
        self.assertEqual((cpu.REG[RSP], cpu.read_mem(0xf8, 8)), (0xf8, 0x100))

    def test_pop_rsp_prefers_memory(self):
        cpu = run_bytes("b04f00", {RSP: 0xf8}, {0xf8: 0x188})
        self.assertEqual(cpu.REG[RSP], 0x188)

    def test_memory_error_still_writes_rsp(self):
        cpu = run_bytes("a00f00")
        self.assertEqual((cpu.STAT, cpu.PC, cpu.REG[RSP]), (ADR, 0, 2**64 - 8))

    def test_truncated_fetch(self):
        cpu = run_bytes("30f0", size=8)
        self.assertEqual((cpu.STAT, cpu.PC), (ADR, 0))

    def test_invalid_encoding(self):
        for code in ("ff", "6403", "77", "30ff", "50f3", "a000"):
            with self.subTest(code=code):
                cpu = run_bytes(code)
                self.assertEqual((cpu.STAT, cpu.PC, len(cpu.trace)), (INS, 0, 1))

    def test_signed_overflow(self):
        cpu = run_bytes("600300", {RBX: 2**63 - 1, RAX: 1})
        self.assertEqual(cpu.CC, {"SF": 1, "OF": 1, "ZF": 0})
        self.assertFalse(cpu.check_cond(2))  # jl uses SF XOR OF
        cpu = run_bytes("610300", {RBX: 2**63, RAX: 1})
        self.assertEqual(cpu.CC, {"SF": 0, "OF": 1, "ZF": 0})
        self.assertTrue(cpu.check_cond(2))

    def test_jne_both_paths(self):
        for count, target in [(1, 11), (2, 12)]:
            cpu = run_bytes("6103740c000000000000001000", {RBX: count, RAX: 1})
            self.assertEqual(cpu.trace[1]["PC"], target)
            self.assertEqual(cpu.STAT, HLT)

    def test_cmovne_both_paths(self):
        for x, expected in [(0, 9), (5, 5)]:
            cpu = run_bytes("6200240300", {RAX: x, RBX: 9})
            self.assertEqual(cpu.REG[RBX], expected)
            self.assertEqual(cpu.trace[1]["STAT"], AOK)


if __name__ == "__main__":
    unittest.main(verbosity=2)
