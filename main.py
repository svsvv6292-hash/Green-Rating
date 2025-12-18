import os
import sys
import customtkinter as ctk
from db import DBManager
from ui import AppUI

# Налаштування теми customtkinter
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("green")

def resource_path(relative_path):
    """
    Отримує абсолютний шлях до ресурсу.
    Потрібно для того, щоб програма знаходила файли (наприклад, іконку)
    і при запуску в Python, і коли вона запакована в .exe файл.
    """
    try:
        # PyInstaller створює тимчасову папку і зберігає шлях у _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

# Використовуємо функцію для отримання шляху до іконки
ICON_PATH = resource_path("icon.ico")

class SplashScreen(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("")
        self.overrideredirect(True)  # Прибираємо рамки вікна

        # Центрування вікна
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        width = 400
        height = 200
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{int(x)}+{int(y)}")

        self.configure(fg_color="#1E1E1E")

        # Логотип (Емодзі як приклад, можна замінити на зображення)
        ctk.CTkLabel(self, text="♻️", font=("Arial", 60)).pack(pady=(30, 10))
        ctk.CTkLabel(self, text="Зелений Рейтинг", font=("Times New Roman", 28, "bold"), text_color="#4CAF50").pack()
        ctk.CTkLabel(self, text="Завантаження...", font=("Times New Roman", 12), text_color="#A9A9A9").pack(pady=(10, 0))

        # Гарантуємо, що заставка буде поверх інших вікон
        self.lift()
        self.attributes('-topmost', True)

def main():
    # 1. Ініціалізація БД
    print("Main: Ініціалізація DBManager...")
    db_manager = DBManager()

    # 2. Налаштування головного вікна
    print("Main: Створення AppUI...")
    app = AppUI(db_manager)
    app.withdraw()  # Ховаємо головне вікно, поки йде завантаження

    # Встановлення іконки (безпечний шлях)
    if os.path.exists(ICON_PATH):
        try:
            app.iconbitmap(ICON_PATH)
        except Exception as e:
            print(f"Warning: Could not load icon: {e}")

    # 3. Функція коректного виходу
    def on_closing():
        print("Main: Закриття програми та з'єднання з БД...")
        db_manager.close()
        app.destroy()

    # Перехоплюємо подію натискання на хрестик
    app.protocol("WM_DELETE_WINDOW", on_closing)

    # 4. Показ сплеш-скріна
    splash = SplashScreen(app)

    def finish_loading():
        print("Main: Завантаження завершено. Показ головного вікна.")
        splash.destroy()
        app.deiconify() # Показуємо головне вікно

    # Імітація завантаження (2 секунди)
    app.after(2000, finish_loading)

    # 5. Запуск
    app.mainloop()

if __name__ == "__main__":
    main()