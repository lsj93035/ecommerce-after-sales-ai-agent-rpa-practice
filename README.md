# Ecommerce After-sales AI Agent RPA Practice

基于 Dify + 影刀 RPA + 墨刀的电商售后工单自动化处理系统实践项目。

本项目面向数码配件电商店铺售前售后场景，设计 AI 客服 Agent 与 RPA 工单自动处理流程，实现从售后工单读取、AI 分类判断、风险识别、转人工判断到结果回写的自动化闭环。

## 项目定位

传统电商售后客服场景中，退款退货、物流发货、商品安全、投诉纠纷、订单查询等问题数量多、重复度高，但又存在高风险场景，不能完全交给 AI 自由回答。

本项目将 Dify AI Agent 作为智能分析模块，影刀 RPA 作为工单批处理执行模块，墨刀作为后台产品原型展示工具，形成一个可演示的 AI 售后工单处理 Demo。

## 核心目标

- 搭建数码配件店铺售前售后知识库。
- 通过 Dify Agent 实现工单问题理解、分类、风险等级判断和推荐话术生成。
- 通过 Prompt、知识库约束、兜底规则和转人工规则控制 AI 输出边界。
- 使用影刀 RPA 批量读取 Excel 工单并调用 AI 能力。
- 将 AI 处理结果回写到工单表，方便客服/运营查看。
- 使用墨刀规划客服后台原型，展示产品化落地形态。

## 技术栈与工具

- Dify
- DeepSeek Chat
- SiliconFlow Embedding / Rerank
- 影刀 RPA
- Excel
- 墨刀

## 系统流程

```text
待处理工单 Excel
    ↓
影刀 RPA 循环读取工单
    ↓
生成 Dify 请求体
    ↓
调用 Dify AI Agent
    ↓
返回问题分类 / 风险等级 / 转人工判断 / 推荐话术
    ↓
影刀 RPA 写回 Excel
    ↓
客服或运营查看处理建议
```

## 项目截图

> 以下图片为基于项目设计生成的 Demo / Prototype 展示图，不包含真实用户订单或隐私数据。

### 整体流程

![workflow overview](screenshots/workflow-overview.png)

### Dify Agent 规则设计

![dify agent rules](screenshots/dify-agent-rules.png)

### 影刀 RPA 流程

![yingdao rpa flow](screenshots/yingdao-rpa-flow.png)

### 工单处理结果示例

![excel ticket result](screenshots/excel-ticket-result.png)

### 客服后台原型示意

![ticket list prototype](screenshots/modao-ticket-list.png)

![ticket detail prototype](screenshots/modao-ticket-detail.png)

![ai suggestion prototype](screenshots/modao-ai-suggestion.png)

## 已完成内容

- 梳理数码配件电商售前售后业务流程。
- 基于 Dify 搭建 AI 客服 Agent。
- 配置商品知识库、售前 FAQ、售后规则和转人工策略。
- 接入 DeepSeek 对话模型。
- 使用 SiliconFlow Embedding / Rerank 优化知识库检索链路。
- 设计退款、投诉、商品安全、隐私越权等高风险场景规则。
- 规划影刀 RPA 工单批处理流程。
- 规划墨刀客服后台原型页面。
- 构建典型测试工单集，验证分类、风险判断和兜底效果。

## 仓库结构

```text
.
├── README.md
├── docs
│   ├── 01-project-background.md
│   ├── 02-agent-design.md
│   ├── 03-rpa-workflow.md
│   ├── 04-ticket-field-design.md
│   ├── 05-prototype-plan.md
│   ├── 06-test-cases.md
│   └── 07-resume-description.md
└── data
    └── sample-after-sales-tickets.csv
```

## 合规与边界

本项目为个人学习与作品集 Demo，不接入真实订单系统，不处理真实用户隐私数据，不自动退款、自动赔偿或替代人工客服。高风险场景只生成处理建议，并引导转人工处理。
