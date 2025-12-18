import sqlite3
import datetime
import json
import os
import platform
from typing import List, Dict, Any, Tuple, Optional


class DBManager:
    def __init__(self, db_filename: str = "green_rating_v2.db"):
        # Визначаємо шлях до системної папки AppData (де зберігаються дані програм)
        self.db_path = self._get_app_data_path(db_filename)

        self.conn = None
        self.cursor = None
        self.connect()
        self.create_tables()
        self.initialize_default_prices()

    def _get_app_data_path(self, filename):
        """Отримує шлях до прихованої папки AppData/Local/GreenRatingApp"""
        # ---------------------------------------------------------------
        # ЦЯ ЛОГІКА МАЄ БУТИ ІДЕНТИЧНОЮ В ОСНОВНІЙ ПРОГРАМІ ТА ГЕНЕРАТОРІ!
        # ---------------------------------------------------------------
        if platform.system() == "Windows":
            base_dir = os.getenv('LOCALAPPDATA')
        else:
            # Для MacOS/Linux
            base_dir = os.path.join(os.path.expanduser("~"), ".local", "share")

        # Створюємо папку для нашої програми, якщо її немає
        app_dir = os.path.join(base_dir, "GreenRatingApp")
        if not os.path.exists(app_dir):
            os.makedirs(app_dir)

        return os.path.join(app_dir, filename)

    def connect(self):
        try:
            # Підключаємось по повному шляху в AppData
            self.conn = sqlite3.connect(self.db_path)
            self.cursor = self.conn.cursor()
        except sqlite3.Error as e:
            print(f"Помилка підключення до БД: {e}")

    def create_tables(self):
        try:
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS Records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    class_group TEXT NOT NULL,
                    student_name TEXT,
                    waste_type TEXT NOT NULL,
                    amount REAL NOT NULL
                )
            ''')
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS Settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            ''')
            self.conn.commit()
        except sqlite3.Error as e:
            print(f"Помилка створення таблиць: {e}")

    def initialize_default_prices(self):
        try:
            self.cursor.execute("SELECT count(*) FROM Settings WHERE key='waste_prices'")
            if self.cursor.fetchone()[0] == 0:
                initial_prices = {
                    "Пластик": 5.0,
                    "Макулатура": 3.5,
                    "Скло": 1.0,
                    "Батарейки": 50.0
                }
                self.set_waste_prices(initial_prices)
        except sqlite3.Error as e:
            print(f"Помилка ініціалізації цін: {e}")

    def get_waste_prices(self) -> Dict[str, float]:
        try:
            self.cursor.execute("SELECT value FROM Settings WHERE key='waste_prices'")
            result = self.cursor.fetchone()
            if result and result[0]:
                return json.loads(result[0])
        except Exception as e:
            print(f"Помилка отримання цін: {e}")

        return {"Пластик": 0.0, "Макулатура": 0.0, "Скло": 0.0, "Батарейки": 0.0}

    def set_waste_prices(self, prices: Dict[str, float]):
        try:
            json_prices = json.dumps(prices)
            self.cursor.execute('''
                INSERT OR REPLACE INTO Settings (key, value)
                VALUES (?, ?)
            ''', ('waste_prices', json_prices))
            self.conn.commit()
        except sqlite3.Error as e:
            print(f"Помилка збереження цін: {e}")

    def add_record(self, class_group: str, student_name: str, waste_type: str, amount: float):
        timestamp = datetime.datetime.now().isoformat()
        self.cursor.execute(
            "INSERT INTO Records (timestamp, class_group, student_name, waste_type, amount) VALUES (?, ?, ?, ?, ?)",
            (timestamp, class_group, student_name, waste_type, amount)
        )
        self.conn.commit()

    def get_first_record_timestamp(self) -> Optional[str]:
        self.cursor.execute("SELECT MIN(timestamp) FROM Records")
        result = self.cursor.fetchone()
        return result[0] if result else None

    def get_total_waste_amounts(self) -> Dict[str, float]:
        self.cursor.execute("SELECT waste_type, SUM(amount) FROM Records GROUP BY waste_type")
        return {row[0]: row[1] for row in self.cursor.fetchall()}

    def get_weighted_class_stats(self, waste_type: str = "Пластик") -> List[Tuple]:
        self.cursor.execute(
            "SELECT class_group, SUM(amount) FROM Records WHERE waste_type = ? GROUP BY class_group ORDER BY SUM(amount) DESC",
            (waste_type,)
        )
        return self.cursor.fetchall()

    def get_weighted_student_stats(self, waste_type: str = "Пластик") -> List[Tuple]:
        self.cursor.execute(
            "SELECT student_name, class_group, SUM(amount) FROM Records WHERE student_name != '' AND waste_type = ? GROUP BY student_name, class_group ORDER BY SUM(amount) DESC",
            (waste_type,)
        )
        return self.cursor.fetchall()

    def get_all_records(self) -> List[Tuple]:
        self.cursor.execute(
            "SELECT id, timestamp, class_group, student_name, waste_type, amount FROM Records ORDER BY timestamp DESC")
        return self.cursor.fetchall()

    def delete_record(self, record_id: int) -> bool:
        self.cursor.execute("DELETE FROM Records WHERE id = ?", (record_id,))
        self.conn.commit()
        return self.cursor.rowcount > 0

    def clear_all_records(self):
        self.cursor.execute("DELETE FROM Records")
        self.conn.commit()

    def close(self):
        if self.conn:
            self.conn.close()