class TableError(Exception):
    """Базовый класс исключений пакета."""
    pass

class TableIndexError(TableError):
    """Исключение при неверном индексе строки или столбца."""
    pass

class TableTypeError(TableError):
    """Исключение при несоответствии типов данных."""
    pass

class TableIOError(TableError):
    """Исключение при ошибках загрузки/сохранения."""
    pass

class TableOperationError(TableError):
    """Исключение при ошибках арифметики или логики."""
    pass

class TableMergeError(TableError):
    """Исключение при ошибках слияния таблиц."""
    pass