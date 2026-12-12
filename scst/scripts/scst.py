"""Run the linked SCST library's query or plan command in the caller's project."""
import argparse
from pathlib import Path
import runpy
import sys


def main():
    commands = {"query": "query_code_library.py", "plan": "create_analysis_plan.py"}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=commands)
    command = parser.parse_args(sys.argv[1:2]).command
    del sys.argv[1]

    script = Path(__file__).resolve().parents[2] / "scripts" / commands[command]
    repair = "请恢复完整的 SCST 中心库，并将技能目录重新联接到仓库中的 scst 目录。"
    if not script.is_file():
        parser.error(f"找不到中心库脚本 {script}。{repair}")
    try:
        runpy.run_path(str(script), run_name="__main__")
    except ModuleNotFoundError as error:
        parser.error(f"无法加载 {script} 所需的模块 {error.name}。{repair}")


if __name__ == "__main__":
    main()
