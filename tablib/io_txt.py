from .exceptions import TableIOError

def save_table(table, filename):
    """Сохранение текстового представления таблицы."""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            if not table.headers:
                f.write("[Empty Table]")
                return

            col_widths = [len(str(h)) for h in table.headers]
            for row in table.rows:
                for i, val in enumerate(row):
                    s_val = str(val) if val is not None else ""
                    col_widths[i] = max(col_widths[i], len(s_val))
            
            header_row = " | ".join(str(h).ljust(w) for h, w in zip(table.headers, col_widths))
            f.write(header_row + "\n")
            f.write("-" * len(header_row) + "\n")
            
            for row in table.rows:
                row_str = []
                for i, val in enumerate(row):
                    s_val = str(val) if val is not None else ""
                    row_str.append(s_val.ljust(col_widths[i]))
                f.write(" | ".join(row_str) + "\n")
    except Exception as e:
        raise TableIOError(f"Ошибка записи TXT: {e}")