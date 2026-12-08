# 文献引路

文献引路是面向个人研究的文献阅读助手。上传论文后，你可以检索自己的文献库，围绕选定的文献提问，并从回答中的引用回到 PDF 原页。

## 从干净克隆验收并启动

准备 Git、Bash 和可运行 Linux 容器的 Docker（含 Compose 2.24.4 或更高版本）。Windows 使用 Git for Windows 和 Docker Desktop。先启动 Docker。

在 Windows PowerShell 中运行：

```powershell
.\paperclaw.cmd
```

在 Linux 的 Bash 运行：

```bash
bash ./paperclaw.sh
```

入口依次检查 Docker 和端口、准备项目工具及配置、运行常规门禁、安全门禁、隔离问答，再启动日常服务。首次运行需联网下载 Python、Node.js、测试依赖等工具，并由 Docker 拉取或构建镜像。Windows 验收副本连同工具和依赖约为 441 MiB，Docker 镜像、构建缓存和数据库卷另占空间。重跑会复用已有工具和镜像层，并重新执行测试和在线依赖审计。

首次运行自动生成本克隆的数据库密码和 `.env`。已有配置和数据库卷会保留。若提示已有数据库卷但缺少配置，请恢复原 `.env`。模型凭证可稍后按下文填写。隔离问答通过代表实际接口、检索、出处和流式回答通过受控样例；真实模型的效果须另外评测。

命令成功退出后，打开 [首页](http://localhost:8000/) 或 [健康接口](http://localhost:8000/health)。首页应可注册和登录，健康接口应返回 `status=ok` 和 `checks.database=up`。若要在同机验收第二份克隆，请在启动前为该终端设置独立的 `COMPOSE_PROJECT_NAME`、`PAPERCLAW_HTTP_PORT`、`PAPERCLAW_COMPANION_PORT`；后续运维该克隆时沿用这三项设置。默认端口为 8000 和 8001。

准备或验收失败时，按终端标出的阶段处理后重跑同一命令。部署阶段可用 `docker compose ps -a` 和 `docker compose logs migrate worker api` 检查。停止日常服务用 `docker compose down`，数据库保存在卷中。

### 查看 Linux 自动验收结果

GitHub Actions 的 **Verified startup** 工作流在临时 Ubuntu 机器上使用同一条 Linux 命令。展开 `linux` 作业，可依次查看首次启动、安全审计中断时保留原服务、恢复后用原账号读回 PDF 的结果。[工作流定义](.github/workflows/verified-startup.yml) · [候选版本的运行日志](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/48017376940)

## 手工配置与启动

安装 Git 和 Docker（含 Docker Compose），启动 Docker 后，在 PowerShell 中下载项目并创建配置文件。

```powershell
git clone https://github.com/Sleepy-sunflower/PaperClaw.git
cd PaperClaw
Copy-Item .env.example .env
```

macOS 和 Linux 使用 `cp .env.example .env`。首次启动前，在 `.env` 中填写 `POSTGRES_USER`、`POSTGRES_PASSWORD`、`POSTGRES_DB`，并将 `DATABASE_URL` 设为 `postgresql://用户名:密码@db:5432/数据库名`。

只配置数据库即可启动并检查健康状态。要让新 PDF 完成入库并支持向量检索，需填写 `EMBEDDING_*`，其中 `EMBEDDING_DIM=2048`。生成问答还需填写 `LLM_*`。模型地址、名称和密钥只放在服务端。[配置模板](.env.example)

### 用 Compose 启动并检查健康状态

在仓库根目录启动服务，待 API 就绪后查询健康状态。

```sh
docker compose up --build -d
curl http://localhost:8000/health
```

健康接口应返回 HTTP 200，且 `status` 为 `ok`、`checks.database` 为 `up`。打开[文献引路首页](http://localhost:8000/)即可注册或登录。使用 `docker compose down` 停止服务，数据保存在 Docker 卷中。

### 测试

如需单独执行 Make 门禁，需准备 GNU Make、Python（CI 使用 3.12）、Node.js 24、Gitleaks 8.30.1 和 Docker Compose 2.24.4 或更高版本。首次在仓库根目录安装测试依赖，再运行两项检查。下面使用本项目 Windows 环境的 Python 路径。

```powershell
D:/Tools/miniconda3/python.exe -m pip install -r tests/requirements.txt
npm ci --prefix frontend --no-audit
npm install --global @fission-ai/openspec@1.13.0
make check
make check-security
```

macOS 和 Linux 将首行的解释器换为 `python3`。`make check` 验证功能、类型、规约、覆盖率和检索性能，`make check-security` 检查依赖、密钥泄露和访问权限。[验收命令与判据](reports/README.md)

## 功能简介

- **个人文献库**支持上传 PDF（每份最大 20 MiB）、查看入库进度、预览、下载和删除。每个账号只能访问自己的文献。
- **正文检索**支持关键词和向量两种方式，结果列出文件名、页码和原文片段，点击即可打开对应页。
- **阅读助手**在所选文献范围内流式回答，按编号列出参考片段。可为不同 Agent 配置角色、技能、文献范围和常用问题模板。
