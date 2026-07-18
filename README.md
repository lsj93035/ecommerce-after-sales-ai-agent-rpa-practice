# 电商售后 AI Agent + RPA 自动化实践

> 基于 Dify 与影刀 RPA 的电商售后工单智能处理 Demo。

[![Dify](https://img.shields.io/badge/Dify-AI%20Agent-111827)](https://dify.ai/)
[![RPA](https://img.shields.io/badge/RPA-%E5%BD%B1%E5%88%80-0f766e)](https://www.yingdao.com/)
[![Excel](https://img.shields.io/badge/Excel-workflow-217346?logo=microsoftexcel&logoColor=white)](./data)

## 项目定位

本项目面向数码配件电商的售前售后场景，使用 Dify AI Agent 完成工单理解与风险判断，再由影刀 RPA 批量读取和回写 Excel，形成“工单读取 → AI 分析 → 风险路由 → 结果回写”的自动化闭环。

项目重点是 AI 客服与 RPA 的协同边界：普通问题可以生成处理建议，高风险问题必须转人工，不让模型直接执行退款、赔偿或其他不可逆操作。

## 一句话数据流

**待处理工单 Excel → 影刀 RPA → Dify AI Agent → 分类/风险/转人工/话术 → Excel 回写**

```mermaid
flowchart LR
    A[待处理工单 Excel] --> B[影刀 RPA<br/>循环读取]
    B --> C[构造 Dify 请求]
    C --> D[Dify AI Agent<br/>理解与风险判断]
    D --> E{是否高风险}
    E -->|是| F[转人工建议]
    E -->|否| G[推荐处理话术]
    F --> H[影刀 RPA 回写 Excel]
    G --> H
    H --> I[客服/运营查看结果]
```

## 已实现能力

- 数码配件售前 FAQ、售后规则和商品知识库设计。
- Dify Agent 工单理解、问题分类和风险等级判断。
- 退款、投诉、商品安全、隐私越权等高风险场景规则。
- 转人工判断和推荐客服话术生成。
- 影刀 RPA 批量读取 Excel 工单并调用 AI 能力。
- AI 结果回写 Excel，供客服或运营复核。
- 测试工单集与分类、风险判断、兜底效果验证。
- 墨刀客服后台原型规划，用于展示后续产品化形态。

## AI 与 RPA 的职责边界

| 模块 | 负责内容 |
| --- | --- |
| Dify AI Agent | 理解工单、分类、风险判断、生成建议话术 |
| Prompt / 知识库 | 限制回答范围，约束高风险场景和拒答策略 |
| 影刀 RPA | 读取 Excel、逐条调用 AI、回写结果、批处理执行 |
| 人工客服 | 处理高风险、争议性或需要业务确认的工单 |

## 技术栈

- Dify
- DeepSeek Chat
- SiliconFlow Embedding / Rerank
- 影刀 RPA
- Excel / CSV
- 墨刀（仅用于后续产品原型规划）

## 运行证据

截图不包含真实用户订单或隐私数据。Dify 配置、影刀流程和 Excel 结果为实际跑通材料；墨刀图片属于后续原型规划。

### Dify Agent 配置

![Dify Agent 配置](screenshots/dify-agent-real-config.png)

### 影刀 RPA 真实流程

![影刀 RPA 真实流程](screenshots/yingdao-rpa-real-flow.png)

### Excel 处理结果

结果文件：`data/after_sales_ai_result_v1.xlsx`

![Excel 处理结果](screenshots/excel-real-result.png)

### 流程与规则

![整体流程](screenshots/workflow-overview.png)

![Dify Agent 规则](screenshots/dify-agent-rules.png)

![影刀 RPA 流程](screenshots/yingdao-rpa-flow.png)

### 客服后台原型

![工单列表原型](screenshots/modao-ticket-list.png)

![工单详情原型](screenshots/modao-ticket-detail.png)

![AI 建议原型](screenshots/modao-ai-suggestion.png)

## 文档导航

- [项目背景](docs/01-project-background.md)
- [Agent 设计](docs/02-agent-design.md)
- [RPA 工作流](docs/03-rpa-workflow.md)
- [工单字段设计](docs/04-ticket-field-design.md)
- [产品原型规划](docs/05-prototype-plan.md)
- [测试用例](docs/06-test-cases.md)
- [简历与面试表达](docs/07-resume-description.md)

## 项目边界

本项目是个人学习与作品集 Demo：

- 不接入真实订单系统。
- 不处理真实用户隐私数据。
- 不自动退款、自动赔偿或替代人工客服。
- 高风险场景只生成建议并引导转人工。
- 影刀 RPA 是外部执行能力，本仓库不等同于完整客服后台产品。
