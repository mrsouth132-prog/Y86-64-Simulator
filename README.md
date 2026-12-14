# Y86-64 顺序 CPU 模拟器

项目基于[复旦大学计算机系统基础 Python 模板](https://github.com/ICS-26Fall-FDU/PJ-Y86-Simulator-py)与[课程项目说明](https://ics-26fall-fdu.github.io/project/pj/)。使用 Python 3 标准库。保留模板的输入、状态快照格式、测试数据、评测器与 GitHub Actions 配置。

## 运行

进入含有 cpu.py 的目录。在 PowerShell、命令提示符或 Bash 中执行以下命令。如果系统仅有 python3，请将命令中的两处 python 都换成 python3。

```sh
python test.py --bin "python cpu.py"
python check_edges.py
python demo.py
python demo.py --all
```

第一条运行课程测试，将每条指令执行后的状态与 answer 中的结果对比。评测脚本使用并清理 temp_answer 目录。第二条独立测试地址越界、非法编码、栈指针、有符号溢出和条件判断。第三条读取 test/asum.yo，通过模拟器实际产生的快照显示跳转、累加和返回。第四条输出 34 步完整记录。

若需原始 JSON，在 Windows PowerShell 运行

```powershell
Get-Content -Encoding utf8 .\test\asum.yo | python .\cpu.py
```

在 Bash 运行

```sh
python3 cpu.py < test/asum.yo
```

## 实现

cpu.py 中的 Y86Simulator.load_program 解析 .yo 的地址和十六进制机器码。run 循环按顺序执行当前指令，dump_state 记录 PC、REG、MEM、CC、STAT。

| 方法 | 操作 |
|---|---|
| fetch | 按指令格式解析操作码、可选的寄存器编号和 8 字节常数，计算 valP。 |
| decode | 选择 srcA 与 srcB，从 REG 中读取 valA 和 valB。 |
| execute | 计算地址或运算结果。OPq 更新 ZF、SF 和 OF，条件传送与跳转读取当前条件码。 |
| memory_stage | 读写 8 字节小端数据。call 保存 valP，ret 从旧栈顶读回返回地址。 |
| write_back | 先写 valE 再写 valM，让 popq %rsp 的内存值优先。 |
| update_pc | 根据指令与 Cnd 选择 valP、valC 或 valM。 |

遇到停机指令、非法编码或取指越界，取指后保存状态并停机。访存越界时遵循课程框架，完成写回，保留出错指令的 PC。测试与演示代码独立于模拟器的标准输出。

## 演示结果

asum.yo 逐项累加 4 个 64 位整数，共执行 34 条指令（含 halt）。最终 %rax 为 0x0000abcdabcdabcd，%rsi 为 0，%rsp 为 0x200，PC 为 0x013，STAT 为 2（HLT）。
