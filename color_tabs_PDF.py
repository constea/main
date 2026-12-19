"""Цветные язычки-закладки с вертикальным текстом у края страниц PDF.

Установка:  pip install pymupdf
"""
import pymupdf

# ---------- настройки ----------
INPUT = "input.pdf"
OUTPUT = "output.pdf"

# страницы (с 1) -> язычок или список язычков
TABS = {
    1: "Введение",
    "2-5": "Глава 1",
    "6-9, 12": ["Глава 2", "Задачи"],
}

SIDE = "left"  # "left" или "right"

COLORS = [
    "#DCCBA8",  # песочный
    "#AFC1CF",  # пыльно-голубой
    "#DDB8AA",  # пыльная роза
    "#B5C4A9",  # шалфей
    "#C5BAD0",  # серо-лиловый
    "#CBC5BC",  # тёплый серый
    "#A5C0BA",  # серо-бирюзовый
]
TEXT_COLOR = "#33312E"

# размеры в долях страницы, сняты с образца
TAB_WIDTH = 0.063
TAB_HEIGHT = 0.138
TOP_MARGIN = 0.084
# -------------------------------


def rgb(hex_color):
    return tuple(c / 255 for c in bytes.fromhex(hex_color.lstrip("#")))


def parse_pages(key):
    """Ключ словаря -> список номеров страниц.

    >>> parse_pages(3)
    [3]
    >>> parse_pages("2-4, 7")
    [2, 3, 4, 7]
    """
    pages = []
    for part in str(key).split(","):
        first, _, last = part.partition("-")
        pages += range(int(first), int(last or first) + 1)
    if not pages:
        raise ValueError(f"Пустой диапазон страниц: {key!r}")
    return pages


def wrap(words, font, size, width):
    lines = [words[0]]
    for word in words[1:]:
        if font.text_length(f"{lines[-1]} {word}", size) <= width:
            lines[-1] += f" {word}"
        else:
            lines.append(word)
    return lines


def draw_tab(page, rect, label, color, font, side):
    page.draw_rect(rect, color=None, fill=rgb(color))

    words = label.split()
    if not words:
        return
    pad = rect.width * 0.08
    # текст повёрнут: строка идёт вдоль высоты язычка, строки копятся по ширине
    length, depth = rect.height - 2 * pad, rect.width - 2 * pad

    # кегль: самое длинное слово входит в высоту язычка, все строки - в ширину
    size = min(rect.width * 0.35, length / max(font.text_length(w, 1) for w in words))
    while len(lines := wrap(words, font, size, length)) * size * 1.15 > depth:
        size *= 0.95

    # слева текст читается снизу вверх, справа сверху вниз
    rotate, sign = (90, 1) if side == "left" else (270, -1)
    center_x, center_y = (rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2
    page.insert_font(fontname="tabs", fontbuffer=font.buffer)
    for i, line in enumerate(lines):
        x = center_x + sign * size * (0.93 + 1.15 * (i - len(lines) / 2))
        y = center_y + sign * font.text_length(line, size) / 2
        page.insert_text((x, y), line, fontsize=size, fontname="tabs",
                         rotate=rotate, color=rgb(TEXT_COLOR))


def add_tabs(input_pdf, output_pdf, tabs, side="left", colors=COLORS):
    if side not in ("left", "right"):
        raise ValueError('side должен быть "left" или "right"')

    # страница -> язычки; место и цвет язычка = порядок его появления в словаре
    by_page, order = {}, {}
    for key, labels in tabs.items():
        for label in [labels] if isinstance(labels, str) else labels:
            order.setdefault(label, len(order))
            for number in parse_pages(key):
                by_page.setdefault(number, set()).add(label)

    font = pymupdf.Font("hebo")  # встроенный жирный гротеск, есть кириллица
    # если язычков много, они становятся ниже, чтобы все вошли в один столбец
    step = min(TAB_HEIGHT, (1 - 2 * TOP_MARGIN) / max(len(order), 1))

    with pymupdf.open(input_pdf) as doc:
        wrong = [n for n in by_page if not 1 <= n <= len(doc)]
        if wrong:
            raise ValueError(f"В файле {len(doc)} стр., нет страниц: {sorted(wrong)}")

        for number, labels in by_page.items():
            page = doc[number - 1]
            page.remove_rotation()
            w, h = page.rect.width, page.rect.height
            x = 0 if side == "left" else w * (1 - TAB_WIDTH)
            for label in labels:
                i = order[label]
                y = h * (TOP_MARGIN + i * step)
                rect = pymupdf.Rect(x, y, x + w * TAB_WIDTH, y + h * step)
                draw_tab(page, rect, label, colors[i % len(colors)], font, side)

        doc.save(output_pdf, garbage=3, deflate=True)


if __name__ == "__main__":
    add_tabs(INPUT, OUTPUT, TABS, SIDE)
