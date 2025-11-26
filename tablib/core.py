import copy
import datetime
from .exceptions import (
    TableIndexError, TableTypeError, TableOperationError, TableMergeError
)

class Table:
    def __init__(self, data=None, headers=None):
        # Поддержка None: пустые ячейки хранятся как None
        self.rows = data if data is not None else []
        self.headers = headers if headers is not None else []
        # Словарь типов: {index: type}. По умолчанию str.
        # Поддержка datetime: включаем его в допустимые типы
        self._column_types = {}

    def _get_col_index(self, col_identifier):
        """Внутренний метод: имя столбца или индекс -> индекс."""
        if isinstance(col_identifier, int):
            if 0 <= col_identifier < len(self.headers):
                return col_identifier
            raise TableIndexError(f"Индекс столбца {col_identifier} вне диапазона (0-{len(self.headers)-1}).")
        elif isinstance(col_identifier, str):
            try:
                return self.headers.index(col_identifier)
            except ValueError:
                raise TableIndexError(f"Столбец с именем '{col_identifier}' не найден.")
        else:
            raise TableTypeError("Идентификатор столбца должен быть int или str.")

    # --- Базовые операции ---

    def get_rows_by_number(self, start, stop=None, copy_table=False):
        if stop is None:
            stop = start + 1
        
        if start < 0 or stop > len(self.rows):
             raise TableIndexError(f"Диапазон строк [{start}:{stop}] вне границ.")

        selected_rows = self.rows[start:stop]
        
        if copy_table:
            new_rows = copy.deepcopy(selected_rows)
        else:
            new_rows = selected_rows # Ссылка (View)

        t = Table(new_rows, self.headers)
        t._column_types = self._column_types.copy()
        return t

    def get_rows_by_index(self, *vals, copy_table=False):
        # Индекс = первый столбец (col 0)
        selected_rows = [row for row in self.rows if row[0] in vals]
        
        if copy_table:
            new_rows = copy.deepcopy(selected_rows)
        else:
            new_rows = selected_rows
            
        t = Table(new_rows, self.headers)
        t._column_types = self._column_types.copy()
        return t

    def get_column_types(self, by_number=True):
        result = {}
        for idx, header in enumerate(self.headers):
            t = self._column_types.get(idx, str)
            key = idx if by_number else header
            result[key] = t
        return result

    def set_column_types(self, types_dict, by_number=True):
        valid_types = (int, float, bool, str, datetime.datetime)
        
        for key, type_val in types_dict.items():
            if type_val not in valid_types and type_val is not None: 
                # None type иногда используют как сброс, но здесь требуем явный тип
                raise TableTypeError(f"Недопустимый тип {type_val}")
            
            idx = key if by_number else self._get_col_index(key)
            self._column_types[idx] = type_val

            # Пытаемся привести существующие значения
            # Поддержка None: None пропускаем при конвертации
            for row_idx, row in enumerate(self.rows):
                val = row[idx]
                if val is None:
                    continue
                try:
                    if type_val == datetime.datetime and isinstance(val, str):
                        # Пробуем распарсить ISO формат для datetime
                        row[idx] = datetime.datetime.fromisoformat(val)
                    elif type_val == bool and isinstance(val, str):
                        row[idx] = val.lower() == 'true'
                    else:
                        row[idx] = type_val(val)
                except (ValueError, TypeError) as e:
                    raise TableTypeError(f"Ошибка приведения строки {row_idx}, столбца {idx} ('{val}') к типу {type_val}: {e}")

    def get_values(self, column=0):
        idx = self._get_col_index(column)
        # Возвращаем список значений. Если None - возвращаем None.
        return [row[idx] for row in self.rows]

    def get_value(self, column=0):
        if len(self.rows) != 1:
            raise TableOperationError("Таблица должна содержать ровно одну строку для get_value.")
        return self.rows[0][self._get_col_index(column)]

    def set_values(self, values, column=0):
        idx = self._get_col_index(column)
        target_type = self._column_types.get(idx, str)
        
        if len(values) != len(self.rows):
            raise TableIndexError("Количество значений не совпадает с количеством строк.")

        for i, val in enumerate(values):
            if val is None:
                self.rows[i][idx] = None
                continue
            
            if not isinstance(val, target_type) and target_type != str:
                # Попытка неявного приведения, если это безопасно
                try:
                    self.rows[i][idx] = target_type(val)
                except (ValueError, TypeError):
                     raise TableTypeError(f"Значение {val} (тип {type(val)}) не соответствует типу столбца {target_type}")
            else:
                self.rows[i][idx] = val

    def set_value(self, value, column=0):
        if len(self.rows) != 1:
            raise TableOperationError("Таблица должна содержать ровно одну строку.")
        self.set_values([value], column)

    def print_table(self):
        if not self.headers:
            print("[Empty Table]")
            return
        
        # Расчет ширины с учетом None
        col_widths = [len(str(h)) for h in self.headers]
        for row in self.rows:
            for i, val in enumerate(row):
                s_val = str(val) if val is not None else ""
                col_widths[i] = max(col_widths[i], len(s_val))
        
        header_row = " | ".join(str(h).ljust(w) for h, w in zip(self.headers, col_widths))
        print(header_row)
        print("-" * len(header_row))
        
        for row in self.rows:
            row_str = []
            for i, val in enumerate(row):
                s_val = str(val) if val is not None else ""
                row_str.append(s_val.ljust(col_widths[i]))
            print(" | ".join(row_str))

    # --- Доп. задание: Concat и Split ---
    
    @staticmethod
    def concat(table1, table2):
        if table1.headers != table2.headers:
            raise TableOperationError("Заголовки таблиц не совпадают, объединение невозможно.")
        
        new_rows = copy.deepcopy(table1.rows) + copy.deepcopy(table2.rows)
        t = Table(new_rows, table1.headers)
        t._column_types = table1._column_types.copy()
        return t

    def split(self, row_number):
        if not (0 <= row_number <= len(self.rows)):
            raise TableIndexError("Номер строки для разделения вне диапазона.")
        
        t1 = Table(copy.deepcopy(self.rows[:row_number]), self.headers)
        t2 = Table(copy.deepcopy(self.rows[row_number:]), self.headers)
        t1._column_types = self._column_types.copy()
        t2._column_types = self._column_types.copy()
        return t1, t2

    # --- Доп. задание: Арифметика (add, sub, mul, div) ---

    def _arithmetic(self, column, other, op):
        idx = self._get_col_index(column)
        col_type = self._column_types.get(idx, str)
        
        if col_type not in (int, float):
            raise TableTypeError(f"Арифметическая операция {op} невозможна для типа {col_type}")

        current_vals = self.get_values(column)
        new_vals = []

        # Проверяем, other - это скаляр или другой столбец?
        is_column = False
        other_vals = []
        
        if isinstance(other, str) and other in self.headers:
            is_column = True
            other_vals = self.get_values(other)
        elif isinstance(other, int) and 0 <= other < len(self.headers) and not isinstance(other, bool):
             # Эвристика: если int передан и он в диапазоне колонок - считаем колонкой? 
             # В рамках Python это неоднозначно. Будем считать: если Table.add(col, 5) -> скаляр.
             # Если Table.add(col, "OtherCol") -> вектор.
             pass

        for i, val in enumerate(current_vals):
            operand = other_vals[i] if is_column else other
            
            # Обработка None
            if val is None or operand is None:
                new_vals.append(None) # Результат операции с None есть None
                continue

            try:
                if op == 'add': res = val + operand
                elif op == 'sub': res = val - operand
                elif op == 'mul': res = val * operand
                elif op == 'div':
                    if operand == 0: raise ZeroDivisionError
                    res = val / operand
                else: raise ValueError
                new_vals.append(res)
            except ZeroDivisionError:
                raise TableOperationError("Деление на ноль.")
            except Exception as e:
                raise TableOperationError(f"Ошибка вычисления: {e}")
        
        return new_vals

    def add(self, column, other): return self._arithmetic(column, other, 'add')
    def sub(self, column, other): return self._arithmetic(column, other, 'sub')
    def mul(self, column, other): return self._arithmetic(column, other, 'mul')
    def div(self, column, other): return self._arithmetic(column, other, 'div')

    # --- Доп. задание: Сравнение и Filter ---

    def _compare(self, column, value, op):
        vals = self.get_values(column)
        res = []
        for v in vals:
            if v is None:
                res.append(False) # None не равен ничему, кроме None, но в фильтрации обычно False
                continue
            
            if op == 'eq': r = (v == value)
            elif op == 'ne': r = (v != value)
            elif op == 'gr': r = (v > value)
            elif op == 'ls': r = (v < value)
            elif op == 'ge': r = (v >= value)
            elif op == 'le': r = (v <= value)
            else: r = False
            res.append(r)
        return res

    def eq(self, column, value): return self._compare(column, value, 'eq')
    def ne(self, column, value): return self._compare(column, value, 'ne')
    def gr(self, column, value): return self._compare(column, value, 'gr')
    def ls(self, column, value): return self._compare(column, value, 'ls')
    def ge(self, column, value): return self._compare(column, value, 'ge')
    def le(self, column, value): return self._compare(column, value, 'le')

    def filter_rows(self, bool_list, copy_table=False):
        if len(bool_list) != len(self.rows):
            raise TableIndexError("Длина булевского списка не совпадает с числом строк.")
        
        filtered = [row for row, flag in zip(self.rows, bool_list) if flag]
        
        if copy_table:
            new_rows = copy.deepcopy(filtered)
        else:
            new_rows = filtered
            
        t = Table(new_rows, self.headers)
        t._column_types = self._column_types.copy()
        return t

    # --- Доп. задание: Merge Tables (Сложность 2) ---

    def merge_tables(self, other_table, by_number=True):
        """
        Слияние таблиц.
        by_number=True: Слияние по номеру строки (zip).
        by_number=False: Слияние по значению первого столбца (Index). Аналог SQL JOIN.
        Конфликты имен столбцов решаются добавлением суффиксов _1 и _2.
        """
        # 1. Формирование новых заголовков
        new_headers = []
        col_map_self = []  # индексы столбцов из self
        col_map_other = [] # индексы столбцов из other
        
        # Если join по индексу (1-й столбец), он становится общим, не дублируем его
        skip_other_first_col = not by_number

        # Добавляем заголовки первой таблицы
        for h in self.headers:
            if h in other_table.headers:
                new_headers.append(f"{h}_1")
            else:
                new_headers.append(h)
        
        # Добавляем заголовки второй таблицы
        start_other = 1 if skip_other_first_col else 0
        for i in range(start_other, len(other_table.headers)):
            h = other_table.headers[i]
            if h in self.headers: # Конфликт с оригинальным именем первой таблицы
                 new_headers.append(f"{h}_2")
            else:
                 new_headers.append(h)

        new_rows = []

        if by_number:
            # Слияние строка к строке
            length = min(len(self.rows), len(other_table.rows)) # Inner Join по номеру
            for i in range(length):
                row = self.rows[i] + other_table.rows[i]
                new_rows.append(row)
            # Если нужно Left Join (оставить хвосты) - надо дописать None, но по умолчанию inner проще
        else:
            # Слияние по значению первого столбца (Index)
            # Создаем хэш-мапу для второй таблицы: {index_val: row_data}
            other_index_map = {}
            for row in other_table.rows:
                key = row[0]
                if key not in other_index_map: # Берем первое вхождение
                    other_index_map[key] = row
            
            for row in self.rows:
                key = row[0]
                if key in other_index_map:
                    # Нашли совпадение
                    other_row_part = other_index_map[key][1:] # пропускаем индекс второй таблицы
                    new_rows.append(row + other_row_part)
                else:
                    # Нет совпадения. Заполняем None (Left Join поведение)
                    # или пропускаем (Inner Join). Пусть будет Inner Join для надежности типов.
                    pass 
                    # Для Left Join раскомментировать:
                    # padding = [None] * (len(other_table.headers) - 1)
                    # new_rows.append(row + padding)

        t = Table(new_rows, new_headers)
        # Типы данных теряются при merge или наследуются сложно. Оставляем дефолт (str) или None.
        return t