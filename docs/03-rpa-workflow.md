# 影刀 RPA 流程设计

## 流程目标

使用影刀 RPA 批量读取售后工单 Excel，逐条调用 Dify Agent，获取 AI 处理建议，并将结果写回 Excel。

## 输入文件

```text
售后工单.xlsx
```

输入字段包括：

- ticket_id
- user_question
- product_name
- order_id
- user_emotion
- status

## 处理流程

1. 打开 Excel 工单表。
2. 循环读取待处理工单。
3. 将用户问题、商品名称、订单号、用户情绪拼接为 AI 请求内容。
4. 调用 Dify API。
5. 提取 AI 返回结果。
6. 解析问题分类、风险等级、是否转人工、推荐话术。
7. 写回 Excel 对应行。
8. 导出处理结果文件。

## 输出文件

```text
售后工单处理结果.xlsx
```

输出字段包括：

- issue_category
- risk_level
- need_human
- suggested_reply
- required_info
- rpa_action
- ai_reason

## 异常处理

- API 调用失败：记录错误信息，状态标记为待重试。
- AI 返回为空：标记为需人工确认。
- 工单字段缺失：记录缺失字段，不中断整体流程。
- 命中高风险关键词：强制转人工。

