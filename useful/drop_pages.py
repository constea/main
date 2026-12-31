from pypdf.errors import PyPdfError

parser = argparse.ArgumentParser(description="Удалить страницы из копии PDF.")
parser.add_argument("pdf", type=Path)
parser.add_argument("pages", help="Номера с единицы, например 2,5-8,11")
parser.add_argument("-o", type=Path, help="Путь для новой копии")
args = parser.parse_args()
output = args.o or args.pdf.with_name(args.pdf.stem + "_edited.pdf")

try:
    reader = PdfReader(args.pdf)
    count = len(reader.pages)
    drop = set()
    for item in args.pages.split(","):
        start, sep, end = item.partition("-")
        first = int(start)
        last = int(end) if sep else first
        if not 1 <= first <= last <= count:
            parser.error(f"Недопустимый диапазон {item}. В документе {count} стр.")
        drop.update(range(first - 1, last))

    if len(drop) == count:
        parser.error("Нужно оставить хотя бы одну страницу.")

    writer = PdfWriter()
    writer.append(reader, pages=[i for i in range(count) if i not in drop])
    assert len(writer.pages) == count - len(drop)
    with output.open("xb") as file:
        writer.write(file)
    print(output)
except FileExistsError:
    parser.error(f"Файл {output} уже существует. Укажите другое имя через -o.")
except (OSError, PyPdfError, ValueError) as error:
    parser.error(str(error))
