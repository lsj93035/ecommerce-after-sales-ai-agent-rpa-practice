from pathlib import Path
from openpyxl import load_workbook
from PIL import Image, ImageDraw, ImageFont
import textwrap


ROOT = Path(__file__).resolve().parents[1]
XLSX = ROOT / "data" / "after_sales_ai_result_v1.xlsx"
OUT = ROOT / "screenshots" / "excel-real-result.png"


def font(size=22, bold=False):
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
F_BODY = font(18)
F_SMALL = font(15)
F_TINY = font(14)

BG = "#F6F8FA"
TEAL = "#2E5D6D"
INK = "#14213D"
MUTED = "#64748B"
LINE = "#D8E0E8"
RED = "#DC2626"
ORANGE = "#EA580C"
GREEN = "#16A34A"


def main():
    wb = load_workbook(XLSX, data_only=True)
    ws = wb["AI处理结果"]
    rows = list(ws.iter_rows(min_row=2, max_row=6, values_only=True))

    img = Image.new("RGB", (1650, 980), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1650, 92], fill=TEAL)
    d.text((48, 24), "真实跑通结果：AI处理结果 Sheet", fill="white", font=F_TITLE)
    d.text((50, 112), "来源：data/after_sales_ai_result_v1.xlsx（已脱敏示例工单）", fill=MUTED, font=F_BODY)

    cols = [
        (0, "工单编号", 120),
        (1, "用户问题", 260),
        (2, "商品名称", 210),
        (3, "问题分类", 160),
        (4, "风险", 90),
        (5, "转人工", 95),
        (6, "推荐处理话术", 470),
        (8, "RPA动作", 240),
    ]
    x, y = 40, 170
    row_h = 122
    header_h = 55
    table_w = sum(c[2] for c in cols)
    d.rectangle([x, y, x + table_w, y + header_h], fill="#E8EEF5", outline=LINE)
    cx = x
    for _, label, w in cols:
        d.text((cx + 8, y + 16), label, fill=INK, font=F_SMALL)
        d.line([(cx + w, y), (cx + w, y + header_h + row_h * len(rows))], fill=LINE, width=2)
        cx += w

    for i, row in enumerate(rows):
        yy = y + header_h + i * row_h
        d.rectangle([x, yy, x + table_w, yy + row_h], fill="white" if i % 2 == 0 else "#F8FAFC", outline=LINE)
        cx = x
        for idx, _, w in cols:
            value = "" if row[idx] is None else str(row[idx])
            color = INK
            if idx == 4:
                color = RED if value == "高" else ORANGE if value == "中" else GREEN
            if idx == 5:
                color = RED if value == "是" else GREEN
            wrapped = textwrap.wrap(value, width=max(4, w // 16))[:4]
            ty = yy + 10
            for line in wrapped:
                d.text((cx + 8, ty), line, fill=color, font=F_TINY)
                ty += 22
            cx += w

    OUT.parent.mkdir(exist_ok=True)
    img.save(OUT, quality=95)
    print(OUT)


if __name__ == "__main__":
    main()
