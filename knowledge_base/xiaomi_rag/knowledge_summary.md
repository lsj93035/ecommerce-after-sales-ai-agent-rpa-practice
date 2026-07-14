# 小米官方售后知识库整理摘要

## 数据范围

- 整理目录：`xiaomi_rag/`
- 数据范围：中国大陆小米官网公开帮助、订单、配送、发票、售后政策和产品故障排查页面。
- 明确排除：论坛、知乎、贴吧、个人博客、非官方转载、未经确认的第三方经验。
- 更新时间：2026-07-12
- 版本：v0.1

## 整理规模

- Markdown 文档：13 篇。
- FAQ 条目：53 条。
- FAQ 分类：售后、保修、发票、配送、退款、订单、故障排查。
- 政策分类：售后政策、保修政策、退换货政策。
- 产品分类：手机、路由器、产品支持入口。

每个条目使用以下结构：

```markdown
# 问题

## 回答

答案正文
```

## 数据来源网址

### 服务与政策

- https://www.mi.com/service
- https://www.mi.com/c/service/exchange
- https://order.mi.com/service/security
- https://order.mi.com/service/fhelp
- https://www.mi.com/service/salesupport/return
- https://www.mi.com/service/quick-repair

### 订单、退款、发票和配送

- https://www.mi.com/service/order/orderinfo
- https://www.mi.com/service/order/info
- https://www.mi.com/service/order/cancel
- https://www.mi.com/service/order/invoice
- https://www.mi.com/service/salesupport/invoice
- https://www.mi.com/c/service/help_center/delivery
- https://www.mi.com/service/buy/delivery
- https://www.mi.com/service/buy/postage

### 产品帮助

- https://www.mi.com/service/support
- https://www.mi.com/service/support/charge
- https://www.mi.com/service/support/power
- https://www.mi.com/service/support/startup
- https://www.mi.com/service/support/mobile-phone-automatic-shutdown
- https://www.mi.com/service/support/rom_fail
- https://www.mi.com/service/miwifi/miwifi1/welcome
- https://www.mi.com/service/miwifi/miwifi1/firstuse
- https://www.mi.com/service/miwifi/miwifi1/trouble
- https://www.mi.com/service/index.html

## 清洗与治理规则

- 去除导航栏、页脚、广告、联系我们、客服热线和重复页面区块。
- 保留问题、官方处理路径、适用条件、例外情况、风险提示和停止条件。
- 不把订单号、手机号、账号、验证码、IMEI、SN、地址、发票号码等个人或敏感数据写入知识库。
- 为每个文件保留来源 URL、范围和抓取日期；后续同步时增加内容哈希、版本和生效状态。
- 对“7日退货、15日换货、1年质保、包邮门槛”等易变规则，回答中保留品类差异提示，以当前商品/品类官方页面为准。
- 不混用中国大陆与港澳台政策，不把通用摘要当成具体型号的最终结论。

## 推荐 Chunk 配置

- 推荐最小语义单元：一个完整 FAQ。
- 推荐 Chunk 大小：300-500 个中文字符；允许完整流程条目略短或略长，不强行切断步骤。
- Overlap：0。
- 分隔方式：优先按一级问题标题或 FAQ 条目切分。
- 不要把“申请步骤、材料要求、检测结论、例外情况”拆到不同 Chunk。
- 如果平台必须按长度切分，应优先保留同一 FAQ 的标题、适用条件和完整回答。

## 推荐 Embedding 模型

优先使用与当前环境兼容、可在中国大陆部署的中文 Embedding 模型，例如：

- `BAAI/bge-m3`：多语言和中文检索表现稳定，适合较复杂的售后问题。
- 若使用 SiliconFlow 等托管服务，应固定模型版本并在知识库版本记录中保存模型名。
- Embedding 模型更换后应重新索引，并使用同一测试集比较召回率、引用正确率和拒答表现。

## 推荐 Dify 配置

- 应用类型：Knowledge Retrieval + Agent 或 Chatflow。
- 检索：向量检索与关键词检索混合；对政策、产品型号和日期字段启用 Rerank。
- Top K：初始 5-8，结合测试集调优。
- Score Threshold：初始 0.65-0.75，不能直接照搬，应通过测试集确定。
- Chunk：按 FAQ 标题切分，Overlap 设为 0。
- 回答要求：必须基于检索内容；缺少依据时拒答或转人工；回答附来源标题和 URL。
- 高风险规则：退款、赔偿、订单修改、隐私、账号安全、维修责任和政策争议必须转人工。
- 知识库外问题：明确说明当前资料范围，不编造小米内部订单、库存、物流实时状态或维修检测结果。

## 推荐 RAGFlow 配置

- 文档解析：HTML/Markdown 以标题结构为主；PDF 选择保留标题、表格和列表结构的解析方式。
- Chunk：按 FAQ 条目或标题切分，目标 300-500 字符，Overlap 0。
- Embedding：`BAAI/bge-m3` 或与当前部署环境一致的中文模型。
- Rerank：启用中文 Rerank，并记录模型版本。
- 元数据：产品类别、地区、政策类型、来源 URL、抓取时间、版本、生效状态、访问级别。
- 权限：按知识库或文档标签隔离内部规则、公开政策和模拟工单数据。
- 评估：建立常见问题、边界问题、过期政策、跨品类问题、知识库外问题和高风险问题测试集。
- 发布流程：草稿 -> 清洗 -> 人工抽检 -> 向量化 -> 测试 -> 发布；源网页更新后保留旧版本并支持回滚。

## 企业 Agent 使用边界

本知识库只提供公开信息检索和客服建议。它不代表小米官方，不连接小米内部 CRM、ERP、订单或维修数据库，不执行退款、赔偿、订单修改、账号操作或维修判定。若后续接入企业系统，应使用授权 API/Tool，并为每次查询、回答和写操作记录审计日志。
