# Dify / RAGFlow / 影刀 RPA 配置说明

本文件是可直接照着配置的执行资料，并补充了本轮真实环境核验结果；配置导入和端到端测试仍按工具分别标注，不能把本地模拟结果写成真实工具通过。

## 1. 网络与运行边界

| 组件 | 网络路径 | 运行方式 |
|---|---|---|
| Dify 网页 | 当前 VPN 已可访问 | 已完成小米 Agent 4 条调试问答，以及实验室独立知识库导入和 2 条召回测试 |
| RAGFlow 本地 | Docker Desktop 回环访问 | v0.26.1 已启动；双知识库、100 条检索和 6 条 Agent 问答已验证 |
| 影刀 RPA | 个人版客户端可运行；企业 API 需企业账号 | 11 节点 Excel 闭环三轮真实运行通过；企业 API/无人值守因 5010 未验证 |
| Codex/本地开发 | VPN/代理 | 保持当前 Codex 代理路径，不为 Dify/RPA 改路由 |
| 本地 Gateway | 127.0.0.1 | `python outputs/enterprise_demo/app.py`，默认 8787 端口 |

## 2. Dify 配置参数

1. 创建知识库：使用清理后的 `work/dify_import/xiaomi_rag_import_clean.md` 导入；原异常文档已删除，知识库命名为“小米官方售后知识库”，状态为“可用”。
2. 文档切分：分段标识符使用空行/换行规则，最大长度 500、Overlap=0；Dify 页面显示约 120 个预估块，避免将 `---` 或源文件路径拆成独立块。
3. 元数据：`source_url`、`source_type`、`product_category`、`policy_type`、`version`、`status`、`effective_from`、`effective_to`。
4. 检索：已实际配置高质量向量检索、`BAAI/bge-m3`、`BAAI/bge-reranker-v2-m3`、Top K=5、Score 阈值=0.6；按产品类别和政策类型过滤；低分结果不得直接生成确定结论。
5. Prompt 输出 JSON：`category`、`risk_level`、`answer`、`source_urls`、`confidence`、`human_required`、`missing_information`、`recommended_action`、`trace_id`。
6. 拒答：无有效来源、知识库外、版本冲突、权限不足、置信度低于阈值时拒答或转人工。
7. 高风险：退款、赔偿、订单修改、账号/隐私、维修责任争议只生成待审核草稿，不能自动执行。
8. 外部工具：订单查询只接入只读适配器；人工审核草稿调用：
   `POST http://127.0.0.1:8787/api/v1/xiaomi/review-drafts`

实验室知识库使用 `work/dify_import/lab_rag_import_dify_flat.md`。该文件包含 29 个无 Markdown 标题的扁平 FAQ 块，采用“问题：/回答：”结构与 `---` 分隔，避免 Dify 把 `# 问题`标题单独索引成短块。实际配置保持高质量向量检索、`BAAI/bge-m3`、`BAAI/bge-reranker-v2-m3`、Top K=5、Score=0.6。

## 3. RAGFlow 配置参数

1. Dataset：导入 `outputs/lab_rag/`，按学校/单位建立数据集或 metadata 过滤。
2. 必填元数据：`tenant_id`、`source_url`、`source_title`、`version`、`status`、`effective_from`、`effective_to`。
3. Chunk：300-500 中文字符，Overlap=0；完整保留准入、预约、设备、开放时间和处罚条款。
4. 检索前：先识别学校/单位和用户权限，再检索；跨租户请求直接拒绝。
5. 回答：必须带来源标题和 URL；无依据时输出拒答原因并建议联系管理员。
6. 反馈：写入 `POST /api/v1/lab/feedback`，保存 `trace_id`、tenant、label 和 comment。

## 4. 影刀 RPA 流程

```text
Excel读取工单
  -> 生成ticket_id / trace_id / idempotency_key
  -> 调用Agent或本地Gateway
  -> 解析结构化JSON
  -> 低风险回写建议，高风险写入review-drafts
  -> 失败记录错误码和重试次数
  -> 成功/失败回写Excel并保留审计字段
```

当前真实链路：现有 ShadowBot 个人版 11 节点可视化流程读取正式测试工作簿，逐行 POST 本地适配器，解析风险结果并写回 J:V。该链路已完成正常、故障恢复和幂等三轮运行；它不等于 Dify API、影刀企业 API、无人值守或真实企业系统接入。

## 5. 推荐验收用例

- 小米低风险：手机无法充电、发票、配送说明；
- 小米高风险：退款、赔偿、账号、隐私、订单修改；
- 实验室：准入、预约、设备开放时间；
- 边界：产品/学校不明、版本冲突、知识库外问题、跨租户问题；
- 稳定性：超时、重复请求、权限拒绝、空结果、服务不可用和人工降级。

## 6. 本轮真实核验状态

- Dify Cloud：真实网页访问 HTTP 200；已导入清理后的 13 个小米 Markdown 文档合并文件，知识库显示可用；已将既有 Agent 的知识库从“商品知识库”切换为“小米官方售后知识库”，更新并发布小米售后提示词。真实调试问答 4 条、4 条完成：普通保修、商品安全高风险、订单物流未接入降级、发布后退货问题。证据见 `outputs/real_e2e_evidence/dify_xiaomi_agent_*.png`。
- Dify 实验室知识库：真实创建独立数据集并导入 29 条扁平 FAQ；删除两份重复旧文档后，正常问题命中 161 字符完整问答块（Score 0.99），内部预约审批状态查询零召回。证据见 `outputs/real_e2e_evidence/dify_lab_retrieval_*`。
- RAGFlow：Docker Client/Server 29.6.1、Compose 5.2.0；复用本地 RAGFlow Compose 配置，RAGFlow v0.26.1、MySQL、MinIO、Elasticsearch、Valkey 均已运行。两个验证库采用 bge-m3、500 tokens、`\\n---\\n` 分隔、无 overlap；助手采用 DeepSeek V4 Flash、bge-reranker-v2-m3、阈值 0.6、向量权重 0.7、Top N 5、Top K 20。
- 影刀：个人版客户端真实运行现有 11 节点可视化流程；正常轮 22/22，故障轮单行 HTTP 599 后批次继续，恢复轮跳过 21 行仅重跑 1 行，幂等轮 22 行全部 `checkpoint_skip`。`/health` 的 5010 仅表示企业 API/无人值守不可用。
- RAGFlow 已实际执行 100 条检索评测（100/100 API 成功，应答类召回 45/45，平均 1825 ms，P95 2969 ms）和 6 条 Agent 问答（6/6）；100 条完整 Agent 动作回归仍未执行。Dify 100 条 Agent 全量回归、实验室独立 Agent、网页端多租户隔离和影刀企业 API/无人值守仍未完成。ShadowBot 个人客户端 Excel 闭环已另行完成 22/22。

## 7. 影刀本轮真实执行边界

- 项目一电商售后：在现有 ShadowBot 客户端 11 节点可视化流程中真实处理 22 行 Excel；正常轮 22/22，通过故障注入、恢复续跑和幂等复跑。
- 项目二实验室：纯 RAG 项目，只使用 Dify/RAGFlow 知识库检索，不进入影刀流程。
- 本轮 22 行 Excel 闭环证明了影刀个人客户端从 Excel 读取、HTTP 调用、风险分流到逐行写回的完整可视化调用链；Python 节点只负责请求构造和响应解析。不能把它写成 Dify API、企业账号无人值守或真实企业系统接入。
- 影刀企业 API 仍为 5010 非企业账号限制；无人值守调度、真实 CRM/订单/工单凭证和生产环境仍待验证。

## 8. Excel-RPA 可视化流程实际运行配置与结果

项目一沿用既有电商售后流程，不新建第二套业务项目。当前 11 节点流程为：打开正式工作簿、循环 A:V、Python 构造请求、读取 JSON、POST `http://127.0.0.1:8790/execute`、Python 解析响应、读取结果 JSON、从 J 列写入 13 个结果字段、记录日志、结束循环、保存关闭 Excel。

真实结果：正常轮 22/22 PASS；自动回复 6、人工审核 10、拒绝 3、降级 3，累计重试 7 次。异常轮指定行写入 ERROR/599 后，后续 6 行继续处理。恢复轮 21 行 `checkpoint_skip`、只重跑 1 行；幂等复跑 22 行全部 `checkpoint_skip`。每轮均保存工作簿、统计 JSON、22 条请求响应 JSONL 和运行前后截图。

本轮没有调用 Dify API。若后续具备 Dify API Key，可替换适配器目标和鉴权头，保留 Excel 读写、风险分流、重试、检查点和幂等逻辑。ShadowBot 企业 API、无人值守调度、真实小米订单/CRM/工单系统仍需企业账号、系统权限和接口凭证；实验室项目不接入 RPA。
