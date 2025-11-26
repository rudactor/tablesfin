import csv
import datetime
import os
from .core import Table
from .exceptions import TableIOError, TableTypeError

def load_table(*filenames, auto_detect_types=False):
    """
    Загрузка таблицы из одного или нескольких CSV файлов.
    auto_detect_types: bool - попытка определить типы (int, float, bool, datetime).
    """
    if not filenames:
        raise TableIOError("Список файлов пуст.")

    all_rows = []
    headers = None

    for fname in filenames:
        if not os.path.exists(fname):
            raise TableIOError(f"Файл {fname} не найден.")
            
        try:
            with open(fname, 'r', newline='', encoding='utf-8') as f:
                reader = csv.reader(f)
                try:
                    file_headers = next(reader)
                except StopIteration:
                    continue # Пустой файл
                
                if headers is None:
                    headers = file_headers
                elif headers != file_headers:
                    raise TableTypeError(f"Структура файла {fname} отличается от первого файла.")
                
                # Читаем строки. Пустые строки CSV ('') превращаем в None
                for row in reader:
                    processed_row = [val if val != '' else None for val in row]
                    all_rows.append(processed_row)
                    
        except Exception as e:
            raise TableIOError(f"Ошибка чтения CSV {fname}: {e}")

    table = Table(all_rows, headers)

    if auto_detect_types:
        detect_types(table)
    
    return table

def save_table(table, filename, max_rows=None):
    """
    Сохранение таблицы. Если max_rows задан, разбивает на файлы _1, _2 и т.д.
    """
    if max_rows is None:
        _write_single_csv(table.rows, table.headers, filename)
    else:
        part = 1
        for i in range(0, len(table.rows), max_rows):
            chunk = table.rows[i:i + max_rows]
            part_name = f"{os.path.splitext(filename)[0]}_{part}.csv"
            _write_single_csv(chunk, table.headers, part_name)
            part += 1

def _write_single_csv(rows, headers, fname):
    try:
        with open(fname, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            # При записи None преобразуем в пустую строку
            cleaned_rows = [['' if v is None else str(v) for v in row] for row in rows]
            writer.writerows(cleaned_rows)
    except Exception as e:
        raise TableIOError(f"Ошибка записи CSV: {e}")

def detect_types(table):
    """
    Эвристический анализ типов столбцов.
    Порядок проверки: int -> float -> bool -> datetime -> str
    """
    detected_types = {}
    for col_idx in range(len(table.headers)):
        values = [v for v in table.get_values(col_idx) if v is not None]
        if not values:
            continue # Столбец полностью пуст или None
        
        # Проверка int
        try:
            [int(v) for v in values]
            detected_types[col_idx] = int
            continue
        except ValueError: pass

        # Проверка float
        try:
            [float(v) for v in values]
            detected_types[col_idx] = float
            continue
        except ValueError: pass

        # Проверка bool (True/False/true/false)
        is_bool = True
        for v in values:
            if str(v).lower() not in ('true', 'false'):
                is_bool = False
                break
        if is_bool:
            detected_types[col_idx] = bool
            continue
        
        # Проверка datetime (ISO format)
        is_date = True
        for v in values:
            try:
                datetime.datetime.fromisoformat(str(v))
            except ValueError:
                is_date = False
                break
        if is_date:
            detected_types[col_idx] = datetime.datetime
            continue
            
        detected_types[col_idx] = str # Fallback

    table.set_column_types(detected_types, by_number=True)