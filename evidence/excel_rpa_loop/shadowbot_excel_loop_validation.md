# ShadowBot 个人客户端 Excel 闭环真实验证

更新时间：2026-07-14

## 实际调用链

```text
售后Agent_RPA端到端测试.xlsx
  -> ShadowBot 个人版 11 节点可视化流程读取 22 行输入
  -> 逐行 POST http://127.0.0.1:8790/execute
  -> 本地 RPA 适配器调用 127.0.0.1:8787 企业模拟 Gateway
  -> 解析结构化结果、风险等级、动作、人工标记和错误码
  -> 每行写回并保存正式测试工作簿
  -> 生成 JSONL 请求日志和汇总统计
```

本轮没有调用 Dify API。Dify Cloud 的真实网页 Agent 验证仍以既有 Dify 证据为准；本轮 Excel 闭环使用本地服务完成可审计的个人环境验证，不能表述为已接入小米真实订单、CRM 或售后工单系统。

执行方式说明：本轮复用了现有 ShadowBot 电商流程并真实运行全部 11 个可视化节点。两个 Python 节点只负责构造请求和解析响应；Excel 循环、读取请求体、HTTP POST、读取结果、J:V 写回和保存关闭均由独立节点执行。这样既复用原项目，也避免把本地服务误写成 Dify API 已接通。

## 三轮结果

| 轮次 | 总行数 | 实际处理 | 跳过 | 通过 | 失败 | 结果 |
|---|---:|---:|---:|---:|---:|---|
| 正常主流程 | 22 | 22 | 0 | 22 | 0 | 通过 |
| 异常注入 | 22 | 22 | 0 | 21 | 1 | 指定行 HTTP 599，后续行继续处理 |
| 恢复续跑 | 22 | 1 | 21 | 22 | 0 | 21 行 checkpoint_skip，只恢复故障行 |
| 幂等复跑 | 22 | 0 | 22 | 22 | 0 | 22 行全部 checkpoint_skip |

正常主流程动作分流：自动回复 6 条、人工审核 10 条、拒绝 3 条、降级 3 条；平均业务耗时 67 ms，重试累计 7 次。故障轮对 `loop-exception-016` 注入上游不可用，真实记录 `ERROR/599/retry_count=2` 且没有终止后续行；恢复后仅处理该行，其余 21 行返回 `checkpoint_skip`。第三轮幂等复跑 22 行全部 `checkpoint_skip`，没有重复执行退款或工单类业务动作。

## 真实证据

- `shadowbot_personal_run.xlsx`：影刀真实执行后的逐行写回文件；
- `shadowbot_excel_requests.jsonl`：逐行请求、响应、重试、错误和写回记录；
- `shadowbot_excel_summary.json`：22 行统计；
- `shadowbot_visual_run_20260714_102150_before.png`、`shadowbot_visual_run_20260714_102150_after.png`：正常轮运行前后截图；
- `shadowbot_visual_run_20260714_104253_after.png`：故障轮截图；
- `shadowbot_visual_run_20260714_104444_after.png`：恢复续跑截图；
- `shadowbot_visual_run_20260714_104600_after.png`：幂等复跑截图；
- `round1_shadowbot_visual_pass.xlsx`、`round2_shadowbot_fault_injection.xlsx`、`round2_shadowbot_recovery_resume.xlsx`、`round3_shadowbot_idempotency_rerun.xlsx`：四轮写回结果；
- `round1_shadowbot_visual_http.jsonl`、`round2_shadowbot_fault_http.jsonl`、`round2_shadowbot_recovery_http.jsonl`、`round3_shadowbot_idempotency_http.jsonl`：每轮 22 条 HTTP 事件；
- `shadowbot_ui_after_run.txt`：执行后页面文本证据；
- `round1_shadowbot_visual_summary.json`、`round2_shadowbot_fault_summary.json`、`round2_shadowbot_recovery_summary.json`、`round3_shadowbot_idempotency_summary.json`：四轮统计。

## 仍未验证

- ShadowBot 企业 API、无人值守调度、定时任务和生产凭证；当前 `/health` 仍返回 5010“当前账号不是企业账号”；
- Dify API Key 方式的 Excel 批量调用；
- 小米真实订单系统、CRM、售后工单系统和真实写入动作；
- 实验室项目不接入 RPA，仍保持纯 RAG。
