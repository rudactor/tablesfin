import os
import datetime
from tablib import Table, csv, pickle, txt

def main():
    print("=== 1. Создание таблицы и поддержка типов ===")
    t = Table(headers=["ID", "Name", "Score", "IsActive", "Date"])
    t.rows = [
        [1, "Alice", 10.5, "True", "2023-01-01"],
        [2, "Bob", 20.0, "False", "2023-01-02"],
        [3, "Charlie", 15.5, "True", "2023-01-03"],
        [4, "David", None, "False", None] # Тест None
    ]
    
    # Установка типов + Datetime
    t.set_column_types({
        0: int, 
        2: float, 
        3: bool, 
        4: datetime.datetime
    }, by_number=True)
    
    t.print_table()
    print("Типы столбцов:", t.get_column_types())

    print("\n=== 2. Арифметика (Score + 5) и None ===")
    # David имеет Score=None, результат должен быть None (или пропущен)
    new_scores = t.add("Score", 5.0) 
    print("Новые очки (+5):", new_scores)
    t.set_values(new_scores, "Score") # Обновляем таблицу

    print("\n=== 3. Фильтрация и Логика ===")
    # Оставить тех, у кого Score > 20
    mask = t.gr("Score", 20.0)
    print("Маска фильтрации:", mask)
    filtered = t.filter_rows(mask, copy_table=True)
    filtered.print_table()

    print("\n=== 4. Сохранение/Загрузка (Multi-file CSV) ===")
    # Сохраняем по 2 строки в файл
    csv.save_table(t, "data.csv", max_rows=2)
    # Это создаст data_1.csv и data_2.csv
    
    # Загружаем обратно и автоопределяем типы
    loaded = csv.load_table("data_1.csv", "data_2.csv", auto_detect_types=True)
    print("Загружено из CSV с автотипами:")
    loaded.print_table()
    print("Автотипы:", loaded.get_column_types())

    print("\n=== 5. Merge Tables (Слияние) ===")
    t1 = Table(headers=["ID", "Role"], data=[[1, "Admin"], [2, "User"], [99, "Guest"]])
    t2 = Table(headers=["ID", "Salary"], data=[[1, 1000], [2, 500], [3, 700]])
    
    # Merge по значению ID (Inner Join поведение)
    merged = t1.merge_tables(t2, by_number=False)
    print("Результат Merge по ID:")
    merged.print_table()

    print("\n=== 6. Pickle и TXT ===")
    pickle.save_table(merged, "merged.pkl")
    p_loaded = pickle.load_table("merged.pkl")
    txt.save_table(p_loaded, "report.txt")
    print("Таблица сохранена в report.txt")

    # Чистка
    # for f in ["data_1.csv", "data_2.csv", "merged.pkl", "report.txt"]:
    #     if os.path.exists(f):
    #         os.remove(f)

if __name__ == "__main__":
    main()