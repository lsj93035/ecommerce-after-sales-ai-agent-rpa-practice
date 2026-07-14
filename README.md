# 企业级 AI 电商售后 Agent

基于 Dify + RAG + 影刀 RPA 的数码配件电商售后工单自动化项目。

本仓库是在原有“Excel → 影刀 → Dify → Excel”演示版基础上的企业级完善版。项目不接入真实小米订单、CRM 或售后工单系统，而是使用小米官网公开售后资料、合成订单和本地模拟企业接口，验证完整的产品设计、风险控制和自动化闭环。

## 解决的问题

- 客服重复处理大量物流、退换货、保修和产品咨询。
- 不同客服对退款、投诉、商品安全等高风险问题的处理口径不一致。
- 单纯聊天机器人无法记录处理状态，也不能稳定地把结果交给客服继续处理。
- AI 不能直接编造订单状态、赔偿金额或售后结论。

## 企业级处理链路

```text
售后工单 Excel
    ↓
影刀 RPA 逐行读取
    ↓
构造请求并调用 Agent / 本地企业适配层
    ↓
问题分类 → 风险评估 → 小米官方知识库检索 → 回答生成
    ↓
置信度与规则检查
    ├─ 低风险：生成客服回复
    ├─ 中风险：人工审核草稿
    └─ 高风险：拒答、转人工或降级
    ↓
结果逐行写回 Excel并记录日志
```

项目重点是工单预处理和风险分流，不是让 AI 自动执行退款、赔偿或修改订单。

## 升级内容

相比原始 Demo，本版本增加了：

- 小米官方售后知识库及 Markdown/RAG 组织方式。
- 分类、风险等级、拒答、人工审核和转人工策略。
- 合成订单查询与人工审核草稿接口。
- RBAC、租户上下文、权限拒绝和审计日志。
- 幂等键、重试、超时、降级和失败补偿设计。
- 100 条评测集、接口契约测试和 Excel-RPA 三轮验证。
- 真实 ShadowBot 个人客户端闭环证据，以及 Dify/RAGFlow 的真实验证边界。

## 真实状态边界

- 已真实验证：Dify Cloud 配置与问答、RAGFlow 本地知识库检索、ShadowBot 个人客户端 Excel 流程、本地企业模拟服务和自动化测试。
- 本地模拟验证：合成订单、人工审核草稿、审计、幂等、权限、租户隔离、重试和降级。
- 尚未验证：小米真实订单系统、真实 CRM、真实售后工单系统、ShadowBot 企业 API 和无人值守调度。
- ShadowBot 个人版实际调用的是本地 HTTP 适配器，不能表述为已经调用 Dify API 或小米内部系统。

## 目录

```text
.
├── data/                         原始 Demo 测试数据和结果
├── docs/                         原始设计文档与企业级验收资料
│   └── enterprise/               企业级规格、契约、测试报告、评测集
├── enterprise_demo/              本地标准库企业模拟服务和测试
├── knowledge_base/xiaomi_rag/    小米官方售后 Markdown 知识库
├── evidence/                     RPA、工单批量验证和运行证据
├── screenshots/                  原始 Dify、影刀和 Excel 截图
└── tools/                        数据和截图辅助脚本
```

## 本地运行

在仓库根目录执行：

```powershell
python enterprise_demo/app.py
```

服务默认监听 `http://127.0.0.1:8787`。运行测试：

```powershell
python -m unittest discover -s enterprise_demo -p "test*.py" -v
```

本地 RPA 适配器：

```powershell
python enterprise_demo/rpa_adapter.py
```

## 关键接口

```text
GET  /health
GET  /api/v1/xiaomi/orders/{order_id}
POST /api/v1/xiaomi/review-drafts
GET  /api/v1/audit/logs
```

接口只处理合成数据。人工审核接口使用 `idempotency_key`，重复请求不会重复创建草稿，也不会执行真实退款。

## 验证证据

- [企业级项目规格](docs/enterprise/项目一_小米售后Agent_实现与验收.md)
- [接口契约与测试结果](docs/enterprise/企业接口契约与测试结果.md)
- [最终测试报告](docs/enterprise/最终测试报告.md)
- [完成度清单](docs/enterprise/最终完成度清单.md)
- [ShadowBot Excel 闭环总结](evidence/excel_rpa_loop/final_shadowbot_excel_loop_summary.md)
- [30 条模拟工单批量结果](evidence/ticket_simulation/ticket_batch_summary.json)
- [小米知识库摘要](knowledge_base/xiaomi_rag/knowledge_summary.md)

## 合规说明

本项目使用公开资料和合成数据，不包含真实用户订单、手机号、地址、IMEI、银行卡或企业内部数据。高风险场景只输出建议、拒答或人工审核草稿，不自动执行退款、赔偿、改订单、发货或维修结论。生产部署前必须经过企业账号、系统权限、接口凭证、安全审查和真实数据脱敏验证。
