import pickle
import os
from .core import Table
from .exceptions import TableIOError, TableTypeError

def load_table(*filenames):
    """Загрузка таблицы из нескольких Pickle файлов."""
    if not filenames:
        raise TableIOError("Нет файлов для загрузки.")
        
    all_rows = []
    headers = None
    types = None

    for fname in filenames:
        try:
            with open(fname, 'rb') as f:
                data = pickle.load(f)
                # Ожидаем dict: {'headers': [], 'rows': [], 'types': {}}
                
                if headers is None:
                    headers = data['headers']
                    types = data.get('types', {})
                elif headers != data['headers']:
                    raise TableTypeError(f"Заголовки в {fname} не совпадают.")
                
                all_rows.extend(data['rows'])
        except Exception as e:
             raise TableIOError(f"Ошибка чтения Pickle {fname}: {e}")

    t = Table(all_rows, headers)
    if types:
        t._column_types = types
    return t

def save_table(table, filename, max_rows=None):
    """Сохранение в Pickle с поддержкой разбиения."""
    base_data = {
        'headers': table.headers,
        'types': table._column_types
    }
    
    if max_rows is None:
        base_data['rows'] = table.rows
        _write_pickle(base_data, filename)
    else:
        part = 1
        for i in range(0, len(table.rows), max_rows):
            chunk = table.rows[i:i + max_rows]
            chunk_data = base_data.copy()
            chunk_data['rows'] = chunk
            part_name = f"{os.path.splitext(filename)[0]}_{part}.pkl"
            _write_pickle(chunk_data, part_name)
            part += 1

def _write_pickle(data, fname):
    try:
        with open(fname, 'wb') as f:
            pickle.dump(data, f)
    except Exception as e:
        raise TableIOError(f"Ошибка записи Pickle: {e}")