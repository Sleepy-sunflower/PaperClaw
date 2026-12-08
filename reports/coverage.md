# 后端公共函数覆盖率验收

2026-12-05，四个后端共用模块的可执行语句行覆盖率从 **71/76（93.42%）** 提升到 **76/76（100%）**。新增 7 组配置输入断言，覆盖了原先漏测的 5 个语句行。两次测量的源文件、分母和采集方法相同。[补测前的逐文件数据](evidence/coverage-before.json) · [补测后的逐文件数据](evidence/coverage-after.json)

## 范围与分母

| 模块及函数 | 补测前 | 补测后 | 原漏测行 |
| --- | ---: | ---: | --- |
| `config.py` · `load_settings`、`load_embedding_settings`、`load_chat_settings` | 34/39 | 39/39 | 32、33、47、48、49 |
| `api/auth.py` · `current_user_id` | 9/9 | 9/9 | 无 |
| `api/responses.py` · `business_response`、`json_ok`、`json_error` | 8/8 | 8/8 | 无 |
| `services/passwords.py` · `hash_password`、`password_matches`、`burn_password_check`、`new_token`、`hash_token` | 20/20 | 20/20 | 无 |

以上路径均位于 `backend/app/`。coverage.py 从本次完整 pytest 进程采集执行数据，按固定清单逐文件分析，包含模块级可执行定义。总百分比用全部已覆盖行数除以全部可执行行数，原始计数直接参与门禁判定。未执行文件仍计入分母；缺少预定文件、有效执行数据或分母为零将阻断。函数名用于定位断言，此项考核统计语句行；分支组合、前端和其他后端模块另有测试范围。[统计实现](../tools/shared_coverage.py) · [未执行文件的回归用例](../tests/normal/test_quality_measurements.py)

## 补了哪些漏测

- 数据库连接变量缺失或只含空格时，直接断言 `load_settings` 以退出码 1 中止，且标准错误说明缺少哪项配置。补齐第 32、33 行。
- 其余嵌入参数齐全时，分别传入 2047、2048、2049、非整数文本和空字符串。验证只有 2048 能取得配置，错误值返回空结果。补齐第 47–49 行。[新增的 7 组断言](../tests/boundary/test_shared_function_coverage.py)
- 有效令牌识别、口令哈希和会话令牌的生成及核对由注册、登录和受保护接口的成功路径执行。错误口令与不存在的账号使用相同的公开响应；缺令牌和无效令牌有独立断言。普通响应和流事件的封装分别通过 HTTP 返回体及问答事件核对。聊天配置缺失的分支由问答服务故障用例覆盖。[账号成功路径](../tests/normal/test_user_api.py) · [账号错误输入](../tests/failure/test_user_api_failures.py) · [受保护检索](../tests/failure/test_search_failures.py) · [问答与流事件](../tests/failure/test_question_failures.py)

## 如何复跑与判定

基线为 `c4fff3b644fe73a4173f95c06c6a87b7ea5edaea` 加当前工作区。第一次测量含之前的三查测试和本次覆盖率采集入口，完整 pytest 135 项通过。补测后独立执行 `make coverage`，161 项通过；之后补充的门禁退出状态用例也纳入最终 `make check`。Windows 11、Python 3.14.6、coverage.py 7.18.0、pytest 9.1.1，临时 Docker 测试库。补测后 `make coverage` 耗时 139.70 秒。

仓库根目录执行以下命令。Windows 可使用 `D:/Tools/miniconda3/python.exe` 替换 `python`。

```bash
make coverage
python -m tools.quality_limits coverage test-reports/coverage.json
python -m pytest -q tests/boundary/test_shared_function_coverage.py
```

四个模块规模小，基线的漏测都对应可直接构造的输入；补测后 76 行全覆盖，结果不依赖机器快慢。因此将此固定范围的下限设为 100%，新增未测语句会使检查失败。实测使用 `reports/evidence/coverage-before.json` 回放为退出 1，使用 `reports/evidence/coverage-after.json` 回放为退出 0。提交的阈值只读；临时副本移除一个模块或缺失测量文件时，回放均退出 1。[门槛配置](../tools/quality-limits.json) · [门禁失败用例](../tests/failure/test_quality_gate_failures.py)

## 最终复跑

`make check` 的 163 项后端测试全部通过，一次采集得到 76/76，与独立 `make coverage` 的逐文件 JSON 完全一致。`make check-security` 随后退出 0，耗时 105.21 秒，三项依赖审计分别为高危 0、严重 0、等级待判定 0，密钥扫描及 23 项权限与配置保密用例通过。另外对本次尚未暂存的 21 个实现、测试及证据文件单独运行 Gitleaks，未检出凭据。pytest 提示现有 Starlette TestClient 的 HTTPX 用法将弃用。[完整功能检查与负载结果](bench.md)
