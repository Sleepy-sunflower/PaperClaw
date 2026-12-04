# 文献引路

面向个人研究的文献阅读助手。每份文献只属于上传它的用户。

## 三条硬约束

1. 没有令牌的请求不能列出文献、检索或提问。
2. 文献、片段和检索只限当前令牌对应的用户。不能看到或检索他人的文献。
3. 对话地址、密钥和模型名只放在服务端环境变量里，不进入页面和接口响应。

判据见 `.cursor/rules/3-security.mdc`。

## 门禁 / 提交与评审

提交、合并、发布或打标签时，按技能 `commit-check` 检查。平时改代码不展开这份清单。

## 本机环境

可用的 Python 程序为 `D:\Tools\miniconda3\python.exe`（Git Bash 路径为 `/d/Tools/miniconda3/python.exe`）。执行 Python 和 pytest 时使用这个程序。

其它可用测试途径
- **Shell**：`D:\Tools\Git\bin\bash.exe`（会话默认）。所有命令都是 POSIX 写法，比如 `PYTHONIOENCODING=utf-8 ... | tail -25`、`sed -i`、`md5sum`。README 里那个 ```` ```powershell ```` 只是代码块的语言标签，命令本身在两种 shell 里一样。
- **Python**：`/d/Tools/miniconda3/python.exe`，也就是 miniconda3 base 环境，报出来是 `Python 3.14.6`、`pytest 9.1.1`。始终用 `-m pytest` 而不是裸 `pytest`/`python`，因为 PATH 里的 `python` 是 WindowsApps 的坏存根。每次都带 `PYTHONIOENCODING=utf-8`，否则中文在 GBK 控制台会乱码。
- **前端**：`cd frontend && npm test`（vitest 2.1.9，jsdom），类型检查用 `npx tsc --noEmit`，Node v24.18.0。
- **Docker**：`docker compose config --format json`、两个 `tests/e2e_*.py` 脚本内部调的 `docker compose`，以及 pytest fixture 自己起的 `paperclaw-pytest-pg` 容器。
