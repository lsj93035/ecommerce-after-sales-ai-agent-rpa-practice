# ShadowBot Excel-RPA 真实闭环总结

## 真实调用边界

本轮真实调用链为：

`Excel → 影刀个人版 ShadowBot → 本地适配器 http://127.0.0.1:8790/execute → 企业模拟网关 http://127.0.0.1:8787 → ShadowBot 风险分流与 Excel 写回`

- 本轮没有调用 Dify API。
- 没有连接小米真实订单系统、CRM 或售后工单系统。
- 实验室项目保持纯 RAG，不参与本轮 RPA 流程。

## 第一轮：正常主流程

- 真实处理：22 行
- 通过：22 行；失败：0 行
- 自动回复：6 行
- 人工审核：10 行
- 拒绝：3 行
- 降级：3 行
- 累计重试：7 次
- 平均业务处理耗时：67 ms
- 幂等状态：new 20，replay 2
- 工作簿由 11,985 字节更新为 19,728 字节，J:V 共 13 个结果字段逐行写回。

## 第二轮：异常、继续处理和恢复续跑

### 一次性故障注入

- 对 `request_id=loop-exception-016` 注入一次上游接口不可用。
- 指定行结果：`processing_status=ERROR`、`response_code=599`、`retry_count=2`。
- 后续 6 行仍继续处理并写回 DONE，证明单行异常没有终止整批循环。
- 整体 22 行均完成动作判定，预期动作匹配 22/22。

### 恢复续跑

- 在同一个故障工作簿上恢复运行。
- 21 个已成功 DONE 行返回 `checkpoint_skip`，未重复执行业务动作。
- 仅原 ERROR 行重新执行，并恢复为 DONE。
- 恢复后 22/22 DONE、22/22 PASS。

## 第三轮：幂等复跑

- 对恢复完成的同一工作簿再次运行完整 ShadowBot 流程。
- 22 行全部返回 `checkpoint_skip`。
- 业务结果保持不变，没有产生重复退款、重复工单或重复状态变更。
- 22/22 DONE、22/22 PASS。

## 关键修复

1. 修复第 3 Python 节点持久化残留导致的 `^, 语法错误`。
2. 识别影刀 HTTP 返回对象 `xbot_visual_web_service_rest_response`，从 `.content` 提取 JSON，修复“整数没有 get 属性或方法”。
3. 将 Excel 写回从单单元格修复为 J:V 共 13 列逐行写入。
4. 增加检查点字段，DONE 行只做逻辑跳过，支持恢复续跑和幂等复跑。
5. 所有 Python 在写入影刀前均使用影刀自带解释器预编译；运行级测试另外覆盖影刀旧版 Python 不支持字典 `|` 的兼容性问题。

## 证据索引

- 第一轮结果：`round1_shadowbot_visual_pass.xlsx`
- 第一轮统计：`round1_shadowbot_visual_summary.json`
- 第一轮 HTTP：`round1_shadowbot_visual_http.jsonl`
- 第二轮故障结果：`round2_shadowbot_fault_injection.xlsx`
- 第二轮故障统计：`round2_shadowbot_fault_summary.json`
- 第二轮恢复结果：`round2_shadowbot_recovery_resume.xlsx`
- 第二轮恢复统计：`round2_shadowbot_recovery_summary.json`
- 第三轮幂等结果：`round3_shadowbot_idempotency_rerun.xlsx`
- 第三轮幂等统计：`round3_shadowbot_idempotency_summary.json`
- 每轮运行前后截图：`shadowbot_visual_run_*.png`
- 每轮完整请求响应：`round*_http.jsonl`

## 检查工具说明

一个表格检查工具会把空共享字符串误显示为共享字符串索引（例如 `122`）。原始 XLSX XML 与 openpyxl 读回均确认该 `request_id` 实际为空，不是业务数据被改写。
