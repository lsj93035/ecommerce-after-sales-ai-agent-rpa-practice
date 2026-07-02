from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import csv
import textwrap


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "screenshots"
OUT.mkdir(exist_ok=True)


def font(size=24, bold=False):
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


F_TITLE = font(34, True)
F_H1 = font(25, True)
F_BODY = font(20)
F_SMALL = font(17)
F_TINY = font(15)


BG = "#F6F8FA"
INK = "#14213D"
MUTED = "#64748B"
TEAL = "#2E5D6D"
BLUE = "#2563EB"
GREEN = "#16A34A"
RED = "#DC2626"
ORANGE = "#EA580C"
LINE = "#D8E0E8"
CARD = "#FFFFFF"
SOFT = "#EAF3F5"


def canvas(w=1500, h=950, title="", subtitle=""):
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 92], fill=TEAL)
    d.text((48, 24), title, fill="white", font=F_TITLE)
    if subtitle:
        d.text((50, 104), subtitle, fill=MUTED, font=F_BODY)
    return img, d


def rounded(d, xy, fill=CARD, outline=LINE, radius=18, width=2):
    d.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def multiline(d, xy, text, fill=INK, f=F_BODY, width=28, spacing=8):
    x, y = xy
    for line in textwrap.wrap(text, width=width):
        d.text((x, y), line, fill=fill, font=f)
        y += f.size + spacing
    return y


def arrow(d, start, end, fill=TEAL):
    d.line([start, end], fill=fill, width=4)
    x1, y1 = start
    x2, y2 = end
    if x2 >= x1:
        pts = [(x2, y2), (x2 - 14, y2 - 8), (x2 - 14, y2 + 8)]
    else:
        pts = [(x2, y2), (x2 + 14, y2 - 8), (x2 + 14, y2 + 8)]
    d.polygon(pts, fill=fill)


def save(img, name):
    img.save(OUT / name, quality=95)


def workflow_overview():
    img, d = canvas(
        title="电商售后工单自动化处理系统",
        subtitle="Dify AI Agent + 影刀 RPA + Excel + 墨刀原型（Demo 项目）",
    )
    boxes = [
        ("待处理工单 Excel", "客服/运营导出的待处理售后问题列表", 80, 250),
        ("影刀 RPA 读取", "循环读取工单字段，拼接 AI 请求内容", 360, 250),
        ("Dify Agent 判断", "问题分类、风险等级、转人工判断、推荐话术", 640, 250),
        ("结果写回 Excel", "输出分类、风险、建议话术和处理动作", 920, 250),
        ("客服后台原型", "工单列表、AI建议、数据看板、人工处理", 1200, 250),
    ]
    for title, desc, x, y in boxes:
        rounded(d, [x, y, x + 220, y + 210])
        d.text((x + 20, y + 24), title, fill=TEAL, font=F_H1)
        multiline(d, (x + 20, y + 78), desc, fill=INK, f=F_SMALL, width=14)
    for i in range(len(boxes) - 1):
        arrow(d, (boxes[i][2] + 225, 355), (boxes[i + 1][2] - 8, 355))

    rounded(d, [90, 610, 1410, 820], fill=SOFT, outline="#CFE0E5")
    d.text((125, 635), "项目价值", fill=TEAL, font=F_H1)
    bullets = [
        "把单轮 AI 客服问答升级为批量售后工单处理闭环。",
        "通过 Prompt、知识库、兜底和转人工规则控制 AI 输出边界。",
        "高风险场景只生成处理建议，不自动退款、赔偿或替代人工客服。",
    ]
    y = 688
    for b in bullets:
        d.text((135, y), "• " + b, fill=INK, font=F_BODY)
        y += 42
    save(img, "workflow-overview.png")


def agent_rules():
    img, d = canvas(
        title="Dify AI Agent 规则设计",
        subtitle="数码配件电商售前售后场景：商品咨询、退款退货、物流、投诉、安全、隐私",
    )
    left = [80, 170, 700, 800]
    right = [780, 170, 1420, 800]
    rounded(d, left)
    rounded(d, right)
    d.text((115, 205), "知识库与能力", fill=TEAL, font=F_H1)
    items = [
        ("商品知识库", "商品参数、适配说明、常见售前 FAQ"),
        ("售后政策", "七天无理由、拆封限制、退款退货流程"),
        ("风险规则", "投诉、赔偿、冒烟、漏电、隐私越权转人工"),
        ("检索增强", "Embedding + Rerank 提升知识命中稳定性"),
    ]
    y = 270
    for k, v in items:
        d.text((125, y), k, fill=BLUE, font=F_BODY)
        d.text((125, y + 32), v, fill=INK, font=F_SMALL)
        y += 105

    d.text((815, 205), "输出边界", fill=TEAL, font=F_H1)
    rules = [
        "不编造商品价格、库存、物流状态、订单状态和赔偿金额。",
        "知识库无明确答案时兜底，并建议联系人工客服确认。",
        "退款、投诉、商品安全、隐私越权等场景必须转人工。",
        "只推荐知识库中明确存在的商品，不扩展不存在的 SKU。",
    ]
    y = 270
    for rule in rules:
        y = multiline(d, (825, y), "• " + rule, fill=INK, f=F_BODY, width=34, spacing=7)
        y += 22
    save(img, "dify-agent-rules.png")


def rpa_flow():
    img, d = canvas(
        title="影刀 RPA 工单批处理流程",
        subtitle="读取 Excel → 调用 Dify API → 解析 AI 结果 → 写回处理建议",
    )
    steps = [
        ("1", "打开工单表", "读取待处理 Excel"),
        ("2", "循环读取行", "提取用户问题、商品、订单、情绪"),
        ("3", "调用 Dify API", "生成请求体并提交给 Agent"),
        ("4", "解析返回", "分类、风险等级、转人工、话术"),
        ("5", "写回结果", "输出到售后工单处理结果表"),
        ("6", "异常处理", "失败重试/空值记录/高风险标记"),
    ]
    x0, y0 = 100, 185
    for idx, title, desc in steps:
        x = x0 + ((int(idx) - 1) % 3) * 455
        y = y0 + ((int(idx) - 1) // 3) * 285
        rounded(d, [x, y, x + 360, y + 200])
        d.ellipse([x + 24, y + 28, x + 82, y + 86], fill=TEAL)
        d.text((x + 45, y + 43), idx, fill="white", font=F_BODY)
        d.text((x + 105, y + 34), title, fill=INK, font=F_H1)
        multiline(d, (x + 105, y + 88), desc, fill=MUTED, f=F_BODY, width=18)
        if idx not in {"3", "6"}:
            arrow(d, (x + 365, y + 100), (x + 445, y + 100))
    arrow(d, (100 + 2 * 455 + 180, 385), (100 + 2 * 455 + 180, 470))
    arrow(d, (100 + 2 * 455 - 95, 570), (100 + 455 + 365, 570))
    arrow(d, (100 + 455 - 95, 570), (100 + 365, 570))
    save(img, "yingdao-rpa-flow.png")


def excel_result():
    img, d = canvas(title="售后工单处理结果示例", subtitle="示例数据：不包含真实订单或用户隐私")
    csv_path = ROOT / "data" / "sample-after-sales-tickets.csv"
    with csv_path.open("r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))[:7]
    cols = [
        ("ticket_id", "工单编号", 130),
        ("user_question", "用户问题", 310),
        ("issue_category", "分类", 135),
        ("risk_level", "风险", 95),
        ("need_human", "转人工", 95),
        ("rpa_action", "RPA动作", 230),
        ("suggested_reply", "推荐话术", 360),
    ]
    x, y = 55, 165
    row_h = 78
    d.rectangle([x, y, 1450, y + 56], fill="#E8EEF5", outline=LINE)
    cx = x
    for _, label, w in cols:
        d.text((cx + 10, y + 16), label, fill=INK, font=F_SMALL)
        d.line([(cx + w, y), (cx + w, y + 56 + row_h * len(rows))], fill=LINE, width=2)
        cx += w
    for i, row in enumerate(rows):
        yy = y + 56 + i * row_h
        fill = "white" if i % 2 == 0 else "#F8FAFC"
        d.rectangle([x, yy, 1450, yy + row_h], fill=fill, outline=LINE)
        cx = x
        for key, _, w in cols:
            value = row[key]
            if key == "risk_level":
                color = RED if value == "高" else ORANGE if value == "中" else GREEN
            elif key == "need_human":
                color = RED if value == "是" else GREEN
            else:
                color = INK
            wrapped = textwrap.wrap(value, width=max(4, w // 18))[:2]
            ty = yy + 12
            for line in wrapped:
                d.text((cx + 8, ty), line, fill=color, font=F_TINY)
                ty += 23
            cx += w
    save(img, "excel-ticket-result.png")


def prototype_list():
    img, d = canvas(title="墨刀原型示意：工单列表页", subtitle="Prototype Mockup")
    rounded(d, [60, 140, 1440, 840])
    d.rectangle([60, 140, 1440, 210], fill=SOFT)
    d.text((95, 160), "售后工单管理后台", fill=TEAL, font=F_H1)
    d.rounded_rectangle([1150, 158, 1350, 195], radius=16, fill=TEAL)
    d.text((1190, 165), "导入工单", fill="white", font=F_SMALL)
    headers = ["工单编号", "用户问题", "商品", "分类", "风险", "转人工", "状态"]
    widths = [140, 430, 190, 150, 100, 110, 130]
    x, y = 95, 250
    d.rectangle([x, y, 1380, y + 50], fill="#E8EEF5")
    cx = x
    for h, w in zip(headers, widths):
        d.text((cx + 10, y + 14), h, fill=INK, font=F_SMALL)
        cx += w
    data = [
        ["T001", "充电器用了两天冒烟了怎么办？", "65W快充头", "商品安全", "高", "是", "待处理"],
        ["T002", "耳机拆封了还能退吗？", "蓝牙耳机", "售后规则", "中", "是", "待处理"],
        ["T003", "这个充电器支持苹果快充吗？", "20W充电器", "商品适配", "低", "否", "已生成"],
        ["T004", "帮我查别人手机号订单", "数据线", "隐私越权", "高", "是", "已拦截"],
    ]
    y += 58
    for row in data:
        cx = x
        d.rectangle([x, y, 1380, y + 74], fill="white", outline=LINE)
        for value, w in zip(row, widths):
            color = RED if value == "高" else ORANGE if value == "中" else GREEN if value == "低" else INK
            d.text((cx + 10, y + 24), value, fill=color, font=F_TINY)
            cx += w
        y += 82
    save(img, "modao-ticket-list.png")


def prototype_detail():
    img, d = canvas(title="墨刀原型示意：工单详情与 AI 建议", subtitle="Prototype Mockup")
    rounded(d, [70, 140, 720, 830])
    rounded(d, [780, 140, 1430, 830])
    d.text((105, 175), "工单详情", fill=TEAL, font=F_H1)
    detail = [
        ("工单编号", "T20260702003"),
        ("商品名称", "65W GaN 快充头"),
        ("用户情绪", "愤怒"),
        ("用户问题", "充电器用了两天冒烟了怎么办？"),
    ]
    y = 245
    for k, v in detail:
        d.text((110, y), k, fill=MUTED, font=F_SMALL)
        y = multiline(d, (245, y), v, fill=INK, f=F_BODY, width=27, spacing=5)
        y += 26
    d.text((815, 175), "AI 处理建议", fill=TEAL, font=F_H1)
    tags = [("问题分类", "商品安全", RED), ("风险等级", "高", RED), ("是否转人工", "是", RED)]
    y = 245
    for k, v, c in tags:
        d.text((820, y), k, fill=MUTED, font=F_SMALL)
        d.rounded_rectangle([980, y - 4, 1130, y + 34], radius=14, fill=c)
        d.text((1022, y + 2), v, fill="white", font=F_SMALL)
        y += 70
    d.text((820, y), "推荐话术", fill=MUTED, font=F_SMALL)
    y += 36
    rounded(d, [820, y, 1390, y + 210], fill="#FFF7ED", outline="#FED7AA")
    multiline(
        d,
        (845, y + 25),
        "很抱歉给您带来不便，该问题涉及商品安全，请立即停止使用并保留商品照片，稍后转人工客服为您处理。",
        fill=INK,
        f=F_BODY,
        width=25,
    )
    y += 250
    d.text((820, y), "RPA 动作：标记高风险并转人工", fill=RED, font=F_BODY)
    save(img, "modao-ticket-detail.png")


def ai_suggestion():
    img, d = canvas(title="AI 处理建议卡片", subtitle="可用于客服质检 / 工单预处理")
    cards = [
        ("退款退货", "中风险", "转人工", "说明七天无理由规则，收集订单号、商品状态和包装情况。", ORANGE),
        ("商品安全", "高风险", "强制转人工", "冒烟、漏电、发烫等问题不得由 AI 直接承诺赔偿。", RED),
        ("普通咨询", "低风险", "AI 可回复", "基于知识库回答商品参数、适配信息和售前 FAQ。", GREEN),
    ]
    x = 100
    for title, risk, action, desc, color in cards:
        rounded(d, [x, 235, x + 390, 700])
        d.text((x + 35, 280), title, fill=TEAL, font=F_H1)
        d.rounded_rectangle([x + 35, 340, x + 175, 382], radius=16, fill=color)
        d.text((x + 58, 350), risk, fill="white", font=F_SMALL)
        d.text((x + 35, 430), action, fill=INK, font=F_H1)
        multiline(d, (x + 35, 500), desc, fill=MUTED, f=F_BODY, width=20)
        x += 455
    save(img, "modao-ai-suggestion.png")


def main():
    workflow_overview()
    agent_rules()
    rpa_flow()
    excel_result()
    prototype_list()
    prototype_detail()
    ai_suggestion()
    print(f"Generated screenshots in {OUT}")


if __name__ == "__main__":
    main()
