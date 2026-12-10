"""PreToolUse 훅: 셸 명령으로 tests/expected/ 를 건드리지 못하게 막는다.

파일 도구(Edit · Write)는 settings.json 의 deny 규칙이 막는다. 이 훅은 그 규칙이 닿지 않는
Bash · PowerShell 명령을 맡는다. 읽기와 쓰기를 가르지 않고, 경로가 들어간 명령은 모두 막는다.
"""
import json
import sys

data = json.load(sys.stdin)
command = str(data.get("tool_input", {}).get("command", ""))
if "tests/expected" in command.replace("\\", "/").lower():
    sys.stderr.reconfigure(encoding="utf-8")
    print("tests/expected/ 는 고치지 않는다(CLAUDE.md 「폴더」). 이 경로가 든 명령은 막혀 있다.", file=sys.stderr)
    sys.exit(2)
