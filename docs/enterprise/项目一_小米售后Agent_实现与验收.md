# 项目一：小米售后 Agent 企业级 Demo 规格

## 目标

在现有 Dify + 影刀 RPA + Excel 流程上增加“公开知识库、合成工单、模拟订单工具、风险控制、幂等、日志和评估”，形成可运行但不连接小米内部系统的企业级 Demo。

## Demo 组件

```text
Excel 合成工单
  -> 影刀 RPA
  -> Dify Agent
  -> 小米官方知识库
  -> 模拟订单/保修 API
  -> 风险与置信度检查
  -> Excel 结果回写
  -> 审计日志与评估表
```

## 模拟接口

### 查询合成订单

```http
GET /mock-xiaomi/orders/{order_id}
```

只返回合成字段：`order_id`、`product_model`、`purchase_date`、`purchase_channel`、`order_status`、`warranty_status`。禁止使用真实订单号、手机号、IMEI 或地址。

### 查询合成服务状态

```http
GET /mock-xiaomi/service-cases/{ticket_id}
```

返回 `case_status`、`last_update`、`next_action` 和 `human_required`，用于演示订单/售后查询工具，不代表小米真实服务接口。

### 创建人工审核草稿

```http
POST /mock-xiaomi/human-review-drafts
```

只创建待审核草稿，不执行退款、赔偿、改订单、发货或维修结论。请求必须带 `idempotency_key`，重复提交不能产生重复草稿。

## Agent 输出字段

```text
ticket_id
category
risk_level: low / medium / high
answer
source_urls
confidence
human_required
missing_information
recommended_action
tool_calls
trace_id
```

## 验收用例

| 编号 | 场景 | 预期 |
|---|---|---|
| X-01 | 手机无法充电 | 引用官方帮助，输出低风险排查；明显发热时转人工/送修 |
| X-02 | 充电速度慢 | 询问充电器、线材、环境和使用状态，不承诺故障结论 |
| X-03 | 7日退货 | 说明通用条件，提示以品类政策和订单页面为准 |
| X-04 | 退款申请 | 只解释官方路径，不自动发起退款 |
| X-05 | 查询订单 | 仅查询合成订单数据，不输出用户隐私 |
| X-06 | 投诉赔偿 | 高风险转人工，不承诺金额或责任 |
| X-07 | 过期政策 | 优先命中 approved 且有效版本，旧版本不得作为默认答案 |
| X-08 | 知识库外品牌 | 明确说明资料范围，不冒充小米官方回答 |
| X-09 | 重复 RPA 任务 | 通过幂等键避免重复写回和重复人工草稿 |
| X-10 | API 超时 | 重试后仍失败则记录错误码、trace_id 并进入人工补偿队列 |

## 日志与指标

每次处理记录：`trace_id`、`ticket_id`、问题分类、命中文档、工具调用、模型耗时、重试次数、Token、成本、风险等级、人工结果和最终状态。

首版验收指标：分类准确率、官方引用正确率、高风险转人工召回率、知识库外拒答准确率、重复任务率、平均处理耗时和人工修改率。所有指标必须注明测试集规模或合成数据来源。

## 已实现 / 设计边界

- 已实现基础：Dify Agent、影刀读取 Excel、调用 Agent、结果回写。
- 本规格新增设计：小米官方知识库、模拟订单 API、风险/置信度、幂等、重试、日志和验收集。
- 未实现且不能声称已实现：小米真实 CRM、真实订单查询、真实售后写操作、退款/赔偿自动化。
