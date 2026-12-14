"""Run the course's asum.yo and display selected events, or all 34 steps."""
import argparse
from contextlib import redirect_stdout
from os import devnull
from pathlib import Path
from cpu import Y86Simulator, HLT


def instructions(program):
    """Index the assembler listing just for display. The CPU loads the bytes itself."""
    listing = {}
    with program.open(encoding="utf-8") as f:
        for line in f:
            raw, _, asm = line.partition("|")
            address, _, code = raw.partition(":")
            if code.strip():
                listing[int(address.strip(), 16)] = " ".join(
                    asm.split("#")[0].split(":")[-1].split())
    return listing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="print every instruction")
    args = parser.parse_args()
    program = Path(__file__).parent / "test" / "asum.yo"
    asm = instructions(program)
    sim = Y86Simulator()
    with program.open(encoding="utf-8") as source:
        sim.load_program(source)
    pc = sim.PC
    # cpu.py keeps its original JSON interface for the grading script.
    with open(devnull, "w", encoding="utf-8") as sink, redirect_stdout(sink):
        sim.run()
    print("asum.yo  |  sum(array, 4)  |  PC before -> PC after")
    for step, state in enumerate(sim.trace, 1):
        instruction = asm[pc]
        name = instruction.split()[0]
        target = state["PC"]
        reg = state["REG"]
        rsp = reg["rsp"]
        zf = state["CC"]["ZF"]
        change = ""
        if name == "call":
            change = f"save {state['MEM'][str(rsp)]:#05x} at {rsp:#05x}"
        elif name == "ret":
            change = f"return to {target:#05x}   rsp={rsp:#05x}"
        elif name == "jmp":
            change = "check count first"
        elif name == "jne":
            outcome = "continue" if zf == 0 else "exit"
            change = f"n={reg['rsi']}  ZF={zf}  {outcome}"
        elif instruction == "addq %r10,%rax":
            change = (f"M[{reg['rdi']:#05x}]={reg['r10']:#014x}  "
                      f"sum={reg['rax']:#014x}")
        elif name == "halt":
            change = "HLT" if state["STAT"] == HLT else "error"
        if args.all or change:
            if not change:
                dest = instruction.split(",")[-1].strip().lstrip("%")
                change = f"{dest}={reg[dest]:#x}  ZF={zf}" if dest in reg else ""
            print(f"[{step:02}] {pc:#05x} -> {target:#05x}  {instruction:20} {change}")
        pc = target
    print(f"\n{len(sim.trace)} instructions  %rax={reg['rax']:#018x}  "
          f"%rsi={reg['rsi']}  %rsp={rsp:#05x}  STAT={state['STAT']}")


if __name__ == "__main__":
    main()
