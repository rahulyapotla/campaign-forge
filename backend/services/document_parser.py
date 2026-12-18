from docx import Document


def parse_docx(file_path: str) -> str:
    document = Document(file_path)
    content = []

    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            content.append(paragraph.text.strip())

    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            content.append(" | ".join(cells))

    return "\n".join(content)