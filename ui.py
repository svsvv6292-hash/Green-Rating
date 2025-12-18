import customtkinter as ctk
from tkinter import messagebox, ttk, filedialog
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import datetime
import os
import csv
import numpy as np
import sys  # Додано для resource_path

# Спроба налаштувати шрифт для графіків
try:
    plt.rcParams["font.family"] = "Times New Roman"
except Exception as e:
    pass



# === ФУНКЦІЯ ДЛЯ ПРАВИЛЬНОГО ЗНАХОДЖЕННЯ РЕСУРСІВ У EXE ===

def resource_path(relative_path):
    """Отримує абсолютний шлях до ресурсу, незалежно від того, чи запущена програма з PyInstaller чи з Python."""
    try:
        # PyInstaller створює тимчасову теку _MEIPASS для ресурсів
        base_path = sys._MEIPASS
    except Exception:
        # У звичайному режимі (Python) використовуємо поточну теку
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


# Шлях до іконки (потрібен файл 'icon.ico' у корені проекту)
ICON_PATH = resource_path("icon.ico")


# =================================================================
# === КЛАС UI ===
# =================================================================

class AppUI(ctk.CTk):
    def __init__(self, db_manager):
        super().__init__()

        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("green")

        self.db = db_manager
        self.title("Зелений Рейтинг")
        self.geometry("1200x800")
        self.min_width = 1000
        self.min_height = 700
        self.minsize(self.min_width, self.min_height)

        # Встановлення іконки для вікна програми (Використовує resource_path)
        try:
            self.iconbitmap(ICON_PATH)
        except Exception:
            pass

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.waste_types = ["Пластик", "Макулатура", "Скло", "Батарейки"]
        self.waste_prices = self.db.get_waste_prices()

        # Кольорова палітра
        self.main_color = "#4CAF50"
        self.hover_color = "#388E3C"
        self.dark_bg = "#1E1E1E"
        self.light_dark_bg = "#2C2C2C"
        self.text_color = "white"
        self.secondary_text = "#A9A9A9"

        self.create_header()

        # Створення вкладок
        self.tabview = ctk.CTkTabview(self,
                                      segmented_button_selected_color=self.main_color,
                                      segmented_button_selected_hover_color=self.hover_color,
                                      segmented_button_fg_color=self.light_dark_bg,
                                      corner_radius=15,
                                      fg_color=self.dark_bg)
        self.tabview.grid(row=1, column=0, padx=40, pady=(10, 40), sticky="nsew")

        self.create_entry_tab(self.tabview.add("Журнал"))
        self.create_stats_tab(self.tabview.add("Аналітика"))
        self.create_dashboard_tab(self.tabview.add("Дашборд"))
        self.create_prices_tab(self.tabview.add("Фінансові підсумки"))

        self.countdown_label_stats = None
        self.countdown_label_dashboard = None
        self.timer_id = None
        self.running = True

        self.update_stats()
        self.update_total_funds()
        self.update_timer_loop()

        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def on_closing(self):
        self.running = False
        if self.timer_id:
            self.after_cancel(self.timer_id)
        self.destroy()

    def create_header(self):
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=40, pady=(20, 0))
        header_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(header_frame, text="Зелений рейтинг v1.0",
                     font=("Times New Roman", 24, "bold"),
                     text_color=self.main_color).grid(row=0, column=0, sticky="w", padx=20)

    # --- ФУНКЦІЇ РОЗРАХУНКУ ---
    def calculate_total_funds(self):
        total_waste_amounts = self.db.get_total_waste_amounts()
        self.waste_prices = self.db.get_waste_prices()

        funds_raised = 0.0
        total_collected_kg = 0.0

        for waste_type, amount in total_waste_amounts.items():
            price = self.waste_prices.get(waste_type, 0.0)
            funds_raised += amount * price
            total_collected_kg += amount

        return funds_raised, total_collected_kg, total_waste_amounts

    def get_eco_impact(self, waste_type, amount):
        """Розраховує CO2 та нові вироби (орієнтовано на 9-11 класи)."""
        # Коефіцієнти економії CO2 (кг CO2 на 1 кг відходів)
        co2_coeffs = {
            "Пластик": 2.5,
            "Макулатура": 0.6,
            "Скло": 0.3,
            "Батарейки": 8.0
        }

        co2_saved = amount * co2_coeffs.get(waste_type, 0.5)

        # Логіка нових виробів (ОНОВЛЕНО: Речі для старшокласників)
        items_text = ""
        if waste_type == "Пластик":
            # Пластик переробляється на корпуси ручок, лінійки, волокно для одягу
            items_text = f"~{int(amount * 20)} ручок"
        elif waste_type == "Макулатура":
            # Папір - для рефератів, чернеток
            items_text = f"~{int(amount * 100)} аркушів А4"
        elif waste_type == "Скло":
            # Хімічний посуд
            items_text = f"~{int(amount * 4)} колб для хімії"
        elif waste_type == "Батарейки":
            # Графіт для олівців, метал для деталей
            items_text = f"~{int(amount * 10)} олівців"
        else:
            items_text = "корисні ресурси"

        return co2_saved, items_text

    def calculate_total_co2(self):
        """Рахує загальний CO2 по всій базі."""
        totals = self.db.get_total_waste_amounts()
        total_co2 = 0.0

        co2_coeffs = {
            "Пластик": 2.5,
            "Макулатура": 0.6,
            "Скло": 0.3,
            "Батарейки": 8.0
        }

        for w_type, amount in totals.items():
            total_co2 += amount * co2_coeffs.get(w_type, 0)

        return total_co2

    # --- ГЕНЕРАЦІЯ ЗВІТІВ (А4 ФОРМАТ) ---

    def _setup_a4_figure(self, title_text):
        """Створює базову фігуру A4 з заголовком."""
        fig = plt.figure(figsize=(11.69, 8.27), dpi=300)
        bg_color = '#F1F8E9'
        fig.patch.set_facecolor(bg_color)

        fig.text(0.5, 0.95, title_text, ha='center', va='top',
                 fontsize=24, fontweight='bold', color='#2E7D32', fontname='Times New Roman')
        fig.text(0.5, 0.91, f"Звіт сформовано: {datetime.datetime.now().strftime('%d.%m.%Y')}",
                 ha='center', va='top', fontsize=12, color='#558B2F', fontname='Times New Roman')

        fig.text(0.5, 0.02, "Зелений Рейтинг - Разом до чистого майбутнього!",
                 ha='center', va='bottom', fontsize=10, style='italic', color='#7CB342')

        return fig

    def create_winners_grid_image(self, output_path, entity_type='student'):
        title_map = {
            'student': "ТОП-4 УЧНІ (ПЕРЕМОЖЦІ ПО КАТЕГОРІЯХ)",
            'class': "ТОП-4 КЛАСИ (ПЕРЕМОЖЦІ ПО КАТЕГОРІЯХ)"
        }

        fig = self._setup_a4_figure(title_map.get(entity_type, "ПЕРЕМОЖЦІ"))
        gs = fig.add_gridspec(2, 2, left=0.1, right=0.9, top=0.85, bottom=0.1, wspace=0.3, hspace=0.4)
        axs = [fig.add_subplot(gs[i, j]) for i in range(2) for j in range(2)]

        for i, waste_type in enumerate(self.waste_types):
            ax = axs[i]
            ax.set_facecolor('white')
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_color('#A5D6A7')
                spine.set_linewidth(2)

            winner_name = "Немає даних"
            winner_amount = 0.0
            sub_info = ""

            if entity_type == 'student':
                stats = self.db.get_weighted_student_stats(waste_type)
                if stats:
                    winner_name = stats[0][0]
                    sub_info = stats[0][1]
                    winner_amount = stats[0][2]
            else:
                stats = self.db.get_weighted_class_stats(waste_type)
                if stats:
                    winner_name = stats[0][0]
                    winner_amount = stats[0][1]
                    sub_info = "Клас-переможець"

            ax.text(0.5, 0.85, waste_type.upper(), ha='center', va='center',
                    fontsize=18, fontweight='bold', color='#1B5E20', transform=ax.transAxes)

            display_name = winner_name
            if len(display_name) > 20:
                display_name = display_name.replace(" ", "\n", 1)

            ax.text(0.5, 0.55, display_name, ha='center', va='center',
                    fontsize=22, fontweight='bold', color='#333333', transform=ax.transAxes)

            ax.text(0.5, 0.35, sub_info, ha='center', va='center',
                    fontsize=16, color='#666666', transform=ax.transAxes)

            ax.text(0.5, 0.15, f"{winner_amount:.2f} кг", ha='center', va='center',
                    fontsize=24, fontweight='bold', color='#D84315', transform=ax.transAxes)

        fig.savefig(output_path, dpi=300, facecolor=fig.get_facecolor())
        plt.close(fig)

    def create_dashboards_grid_image(self, output_path):
        """Створює зображення (А4) з 4 дашбордами, CO2 по центру та Фінансами."""
        fig = self._setup_a4_figure("АНАЛІТИКА ТА ЕКОЛОГІЧНИЙ ВПЛИВ")

        # --- 1. ОТРИМАННЯ ДАНИХ ---
        total_co2 = self.calculate_total_co2()
        funds_raised, _, _ = self.calculate_total_funds()  # Отримуємо суму коштів

        # --- 2. НАЛАШТУВАННЯ СІТКИ ---
        # wspace=0.35 робить відступ між стовпцями (дірка по центру для напису CO2)
        # bottom=0.15 залишає місце внизу для фінансового підсумку
        gs = fig.add_gridspec(2, 2, left=0.05, right=0.95, top=0.85, bottom=0.15, wspace=0.35, hspace=0.3)
        axs = [fig.add_subplot(gs[i, j]) for i in range(2) for j in range(2)]

        # --- 3. НАПИС ПРО CO2 (ПО ЦЕНТРУ) ---
        fig.text(0.5, 0.5, f"{total_co2:.1f} кг CO₂ не викинуто",
                 ha='center', va='center', fontsize=26, fontweight='bold',
                 color='#1565C0',  # Синій колір
                 # boxstyle='round' робить кути рамки заокругленими
                 bbox=dict(facecolor='#F1F8E9', edgecolor='none', alpha=0.9, boxstyle='round,pad=0.5'),
                 fontname='Times New Roman')

        # --- 4. НАПИС ПРО ФІНАНСИ (ВНИЗУ) ---
        fig.text(0.5, 0.08, f"Фінансовий еквівалент: {funds_raised:.2f} ₴",
                 ha='center', va='center', fontsize=24, fontweight='bold',
                 color='#2E7D32',  # Зелений колір
                 fontname='Times New Roman',
                 bbox=dict(facecolor='white', edgecolor='#2E7D32', boxstyle='round,pad=0.5', linewidth=2))

        # --- 5. ГЕНЕРАЦІЯ ГРАФІКІВ ---
        all_class_stats = {wt: self.db.get_weighted_class_stats(wt) for wt in self.waste_types}

        for i, waste_type in enumerate(self.waste_types):
            ax = axs[i]
            stats = all_class_stats.get(waste_type, [])

            ax.set_title(f"{waste_type} (кг)", fontsize=16, fontweight='bold', color='#1B5E20', pad=10)

            if not stats:
                ax.text(0.5, 0.5, "Немає даних", ha='center', va='center', color='gray')
                ax.axis('off')
                continue

            if len(stats) > 5:
                top_stats = stats[:5]
                other_amount = sum(row[1] for row in stats[5:])
                amounts = [row[1] for row in top_stats] + [other_amount]
                labels = [row[0] for row in top_stats] + ["Інші"]
            else:
                amounts = [row[1] for row in stats]
                labels = [row[0] for row in stats]

            if sum(amounts) == 0:
                ax.text(0.5, 0.5, "Сума 0 кг", ha='center', va='center', color='gray')
                ax.axis('off')
                continue

            colors = plt.cm.get_cmap('YlGn_r')(np.linspace(0.3, 0.9, len(amounts)))

            wedges, texts, autotexts = ax.pie(
                amounts,
                labels=labels,
                autopct='%1.1f%%',
                startangle=90,
                colors=colors,
                pctdistance=0.85,
                textprops={'fontsize': 10}
            )

            centre_circle = plt.Circle((0, 0), 0.70, fc='#F1F8E9')
            ax.add_artist(centre_circle)

            total_val = sum(amounts)
            ax.text(0, 0, f"{total_val:.1f}\nкг", ha='center', va='center', fontsize=12, fontweight='bold')
            ax.axis('equal')

        fig.savefig(output_path, dpi=300, facecolor=fig.get_facecolor())
        plt.close(fig)

    def generate_final_folder_report(self, parent_folder):
        try:
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M")
            report_folder_name = f"Звіт_Зелений_Збір_{timestamp}"
            report_dir = os.path.join(parent_folder, report_folder_name)

            os.makedirs(report_dir, exist_ok=True)

            path_students = os.path.join(report_dir, "1_Переможці_Учні.png")
            path_classes = os.path.join(report_dir, "2_Переможці_Класи.png")
            path_dashboards = os.path.join(report_dir, "3_Дашборди.png")

            self.create_winners_grid_image(path_students, entity_type='student')
            self.create_winners_grid_image(path_classes, entity_type='class')
            self.create_dashboards_grid_image(path_dashboards)

            return report_dir

        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося створити звіт:\n{e}")
            return None

    def end_collection_and_save(self):
        response = messagebox.askyesno(
            "Завершення збору",
            "Завершити збір?\n\n"
            "Буде створено папку з 3 фото-звітами (А4) та очищено базу.",
        )

        if response:
            parent_folder = filedialog.askdirectory(title="Оберіть папку для збереження")
            if parent_folder:
                created_folder = self.generate_final_folder_report(parent_folder)
                if created_folder:
                    self.db.clear_all_records()
                    self.update_stats()
                    self.update_total_funds()
                    messagebox.showinfo("Успіх", f"Звіт створено!\nПапка: {created_folder}")

    # --- ІНТЕРФЕЙС (ЖУРНАЛ) ---

    def create_entry_tab(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)
        main_frame = ctk.CTkFrame(tab, corner_radius=15, fg_color=self.light_dark_bg)
        main_frame.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(main_frame, text="Додати новий запис", font=("Times New Roman", 32, "bold"),
                     text_color=self.main_color).grid(row=0, column=0, pady=(40, 30))

        scrollable_frame = ctk.CTkScrollableFrame(main_frame, fg_color="transparent")
        scrollable_frame.grid(row=1, column=0, sticky="nsew", padx=40)
        scrollable_frame.grid_columnconfigure(0, weight=1)

        waste_type_frame = ctk.CTkFrame(scrollable_frame, fg_color="transparent")
        waste_type_frame.grid(row=1, column=0, padx=10, pady=10, sticky="ew")
        waste_type_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(waste_type_frame, text="Тип відходів:", font=("Times New Roman", 16),
                     text_color=self.secondary_text).grid(row=0, column=0, sticky="w", padx=10)
        self.waste_type_optionmenu = ctk.CTkOptionMenu(waste_type_frame, values=self.waste_types,
                                                       font=("Times New Roman", 18), height=50, corner_radius=10,
                                                       fg_color=self.main_color, button_color=self.hover_color,
                                                       button_hover_color=self.hover_color,
                                                       dropdown_fg_color=self.light_dark_bg,
                                                       dropdown_hover_color=self.hover_color,
                                                       dropdown_text_color=self.text_color,
                                                       dropdown_font=("Times New Roman", 16))
        self.waste_type_optionmenu.grid(row=1, column=0, sticky="ew", padx=10, pady=5)

        class_frame = ctk.CTkFrame(scrollable_frame, fg_color="transparent")
        class_frame.grid(row=2, column=0, padx=10, pady=10, sticky="ew")
        class_frame.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkLabel(class_frame, text="Клас:", font=("Times New Roman", 16),
                     text_color=self.secondary_text).grid(row=0, column=0, columnspan=2, sticky="w", padx=10)
        self.class_number_entry = ctk.CTkEntry(class_frame, placeholder_text="Цифра (напр. 7)",
                                               font=("Times New Roman", 18), height=50, corner_radius=10,
                                               fg_color=self.dark_bg, border_color=self.main_color)
        self.class_number_entry.grid(row=1, column=0, sticky="ew", padx=(10, 5), pady=5)
        self.class_letter_entry = ctk.CTkEntry(class_frame, placeholder_text="Літера (напр. А)",
                                               font=("Times New Roman", 18), height=50, corner_radius=10,
                                               fg_color=self.dark_bg, border_color=self.main_color)
        self.class_letter_entry.grid(row=1, column=1, sticky="ew", padx=(5, 10), pady=5)

        student_frame = ctk.CTkFrame(scrollable_frame, fg_color="transparent")
        student_frame.grid(row=3, column=0, padx=10, pady=10, sticky="ew")
        student_frame.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkLabel(student_frame, text="Прізвище та Ім'я учня:", font=("Times New Roman", 16),
                     text_color=self.secondary_text).grid(row=0, column=0, columnspan=2, sticky="w", padx=10)
        self.student_surname_entry = ctk.CTkEntry(student_frame, placeholder_text="Прізвище",
                                                  font=("Times New Roman", 18),
                                                  height=50, corner_radius=10, fg_color=self.dark_bg,
                                                  border_color=self.main_color)
        self.student_surname_entry.grid(row=1, column=0, sticky="ew", padx=(10, 5), pady=5)
        self.student_name_entry = ctk.CTkEntry(student_frame, placeholder_text="Ім'я",
                                               font=("Times New Roman", 18),
                                               height=50, corner_radius=10, fg_color=self.dark_bg,
                                               border_color=self.main_color)
        self.student_name_entry.grid(row=1, column=1, sticky="ew", padx=(5, 10), pady=5)

        self.amount_var = ctk.StringVar()
        self.amount_var.trace_add("write", self.validate_amount)
        self.amount_entry = self.create_input_field_in_scroll(
            scrollable_frame, "Кількість (кг):", "Наприклад, 4.2", 4,
            textvariable=self.amount_var
        )
        self.amount_entry.configure(fg_color=self.dark_bg, border_color=self.main_color)

        ctk.CTkFrame(scrollable_frame, fg_color="transparent", height=40).grid(row=5, column=0)

        add_button = ctk.CTkButton(main_frame, text="Додати запис", command=self.add_record,
                                   font=("Times New Roman", 20, "bold"), fg_color=self.main_color,
                                   hover_color=self.hover_color, height=60, corner_radius=10)
        add_button.grid(row=2, column=0, padx=40, pady=(10, 40), sticky="ew")

    def create_input_field_in_scroll(self, parent, label_text, placeholder_text, row_index, textvariable=None):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=row_index, column=0, padx=10, pady=10, sticky="ew")
        frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(frame, text=label_text, font=("Times New Roman", 16), text_color=self.secondary_text).grid(row=0,
                                                                                                                column=0,
                                                                                                                sticky="w",
                                                                                                                padx=10)
        entry = ctk.CTkEntry(frame, placeholder_text=placeholder_text,
                             font=("Times New Roman", 18), height=50,
                             corner_radius=10,
                             textvariable=textvariable)
        entry.grid(row=1, column=0, sticky="ew", padx=10, pady=5)
        return entry

    def is_valid_float(self, value):
        if not value: return True
        if value.endswith(".") or value.endswith(","):
            test_val = value[:-1]
            if not test_val: return True
            try:
                float(test_val);
                return True
            except ValueError:
                return False
        try:
            val_float = float(value.replace(",", "."))
            return val_float >= 0
        except ValueError:
            return False

    def validate_amount(self, *args):
        content = self.amount_var.get()
        if self.is_valid_float(content):
            self.amount_entry.configure(border_color=self.main_color)
        else:
            self.amount_entry.configure(border_color="red")

    def add_record(self):
        class_number = self.class_number_entry.get().strip()
        class_letter = self.class_letter_entry.get().strip().upper()
        student_surname = self.student_surname_entry.get().strip()
        student_name_val = self.student_name_entry.get().strip()
        amount_str = self.amount_var.get().strip().replace(",", ".")
        waste_type = self.waste_type_optionmenu.get()

        if not class_number or not class_letter or not amount_str or not student_surname or not student_name_val:
            messagebox.showerror("Помилка", "Будь ласка, заповніть всі поля.")
            return

        class_group = f"{class_number}-{class_letter}"
        full_student_name = f"{student_surname} {student_name_val}"

        try:
            amount = float(amount_str)
            if amount <= 0:
                messagebox.showerror("Помилка", "Кількість має бути числом більше нуля.")
                return

            self.db.add_record(class_group, full_student_name, waste_type, amount)

            # --- РОЗРАХУНОК ДЛЯ POPUP ---
            co2_val, items_info = self.get_eco_impact(waste_type, amount)

            # Очищення полів
            self.class_number_entry.delete(0, 'end')
            self.class_letter_entry.delete(0, 'end')
            self.student_surname_entry.delete(0, 'end')
            self.student_name_entry.delete(0, 'end')
            self.amount_var.set("")

            self.update_stats()
            self.update_total_funds()

            # --- ВИВЕДЕННЯ ВІКНА (ВИПРАВЛЕНО) ---
            messagebox.showinfo(
                "Успіх та еко-вплив",
                f"Запис додано!\n\n"
                f"♻️ Екологічний ефект:\n"
                f"- Еквівалент CO₂: {co2_val:.3f} кг\n"
                f"- Нові речі: {items_info}"
            )

        except ValueError:
            messagebox.showerror("Помилка", "Кількість має бути числом.")

    def create_stats_tab(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        header_frame = ctk.CTkFrame(tab, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header_frame.grid_columnconfigure(0, weight=1)
        header_frame.grid_rowconfigure(0, weight=1)

        waste_type_select_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        waste_type_select_frame.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(waste_type_select_frame, text="Аналітика", font=("Times New Roman", 28, "bold"),
                     text_color=self.main_color).pack(side="left", padx=(0, 10))

        self.stats_waste_type_optionmenu = ctk.CTkOptionMenu(
            waste_type_select_frame,
            values=self.waste_types,
            command=self.update_stats_tab,
            font=("Times New Roman", 18),
            height=40,
            fg_color=self.main_color,
            button_color=self.hover_color,
            button_hover_color=self.hover_color,
            dropdown_fg_color=self.light_dark_bg,
            dropdown_hover_color=self.hover_color,
            dropdown_text_color=self.text_color,
            dropdown_font=("Times New Roman", 16)
        )
        self.stats_waste_type_optionmenu.pack(side="left")

        self.countdown_label_stats = ctk.CTkLabel(header_frame, text="", font=("Times New Roman", 14, "bold"),
                                                  justify="right", text_color=self.secondary_text)
        self.countdown_label_stats.grid(row=0, column=1, sticky="e")

        self.stats_frame = ctk.CTkScrollableFrame(tab, corner_radius=15, fg_color=self.light_dark_bg)
        self.stats_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.stats_frame.grid_columnconfigure(0, weight=1)

        self.class_stats_widget = ctk.CTkFrame(self.stats_frame, fg_color="transparent")
        self.class_stats_widget.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.class_stats_widget.grid_columnconfigure(0, weight=1)

        self.student_stats_widget = ctk.CTkFrame(self.stats_frame, fg_color="transparent")
        self.student_stats_widget.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        self.student_stats_widget.grid_columnconfigure(0, weight=1)

        end_collection_button = ctk.CTkButton(tab, text="Збір завершено (створити звіт)",
                                              command=self.end_collection_and_save,
                                              font=("Times New Roman", 20, "bold"),
                                              fg_color=self.main_color, hover_color=self.hover_color, height=60,
                                              corner_radius=10)
        end_collection_button.grid(row=2, column=0, padx=20, pady=(10, 20), sticky="ew")

    def create_dashboard_tab(self, tab):
        # --- ЗМІНА UI ---
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        header_frame = ctk.CTkFrame(tab, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header_frame.grid_columnconfigure(0, weight=1)

        # Фрейм для заголовка та вибору відходів
        title_select_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_select_frame.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(title_select_frame, text="Дашборд по класах", font=("Times New Roman", 28, "bold"),
                     text_color=self.main_color).pack(side="left", padx=(0, 10))

        # Вибір типу відходів для дашборда
        self.dashboard_waste_type_optionmenu = ctk.CTkOptionMenu(
            title_select_frame,
            values=self.waste_types,
            command=self.update_dashboard_tab,
            font=("Times New Roman", 18),
            height=40,
            fg_color=self.main_color,
            button_color=self.hover_color,
            button_hover_color=self.hover_color,
            dropdown_fg_color=self.light_dark_bg,
            dropdown_hover_color=self.hover_color,
            dropdown_text_color=self.text_color,
            dropdown_font=("Times New Roman", 16)
        )
        self.dashboard_waste_type_optionmenu.pack(side="left")

        # Основний фрейм для дашборда (буде містити графік на весь простір)
        self.dashboard_frame = ctk.CTkFrame(tab, corner_radius=15, fg_color=self.light_dark_bg)
        self.dashboard_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.dashboard_frame.grid_columnconfigure(0, weight=1)
        self.dashboard_frame.grid_rowconfigure(0, weight=1)

    def create_price_settings(self, parent):
        prices = self.db.get_waste_prices()
        self.waste_prices = prices
        self.price_vars = {}

        settings_frame = ctk.CTkFrame(parent, corner_radius=15, fg_color=self.dark_bg,
                                      border_color=self.secondary_text, border_width=2)

        ctk.CTkLabel(settings_frame, text="Налаштування цін прийомників (грн/кг)",
                     font=("Times New Roman", 24, "bold"),
                     text_color=self.main_color).pack(pady=(20, 10))

        inner_frame = ctk.CTkFrame(settings_frame, fg_color="transparent")
        inner_frame.pack(fill="x", padx=30, pady=(0, 20))

        for i, waste_type in enumerate(self.waste_types):
            inner_frame.grid_columnconfigure(i, weight=1)
            price_var = ctk.StringVar(value=f"{prices.get(waste_type, 0.0):.2f}")
            self.price_vars[waste_type] = price_var
            ctk.CTkLabel(inner_frame, text=f"{waste_type}:",
                         font=("Times New Roman", 16), text_color=self.secondary_text).grid(row=0, column=i, padx=5,
                                                                                            pady=(5, 0))
            price_entry = ctk.CTkEntry(inner_frame, textvariable=price_var, font=("Times New Roman", 18),
                                       width=120, height=40, corner_radius=8,
                                       fg_color=self.light_dark_bg, border_color=self.main_color)
            price_entry.grid(row=1, column=i, padx=5, pady=(0, 5))

        save_button = ctk.CTkButton(settings_frame, text="Зберегти ціни",
                                    command=self.save_waste_prices,
                                    font=("Times New Roman", 18, "bold"), fg_color=self.main_color,
                                    hover_color=self.hover_color, height=40, corner_radius=8)
        save_button.pack(fill="x", padx=30, pady=(10, 20))

        return settings_frame

    def save_waste_prices(self):
        new_prices = {}
        for waste_type in self.waste_types:
            try:
                price_str = self.price_vars[waste_type].get().strip().replace(",", ".")
                price = float(price_str)
                if price < 0: raise ValueError
                new_prices[waste_type] = price
            except ValueError:
                messagebox.showerror("Помилка", f"Ціна для {waste_type} має бути числом.")
                return

        self.db.set_waste_prices(new_prices)
        self.waste_prices = new_prices
        self.update_total_funds()
        messagebox.showinfo("Успіх", "Ціни на відходи успішно оновлено.")

    def create_prices_tab(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        main_frame = ctk.CTkFrame(tab, corner_radius=15, fg_color=self.light_dark_bg)
        main_frame.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_rowconfigure(2, weight=1)

        self.price_settings_frame = self.create_price_settings(main_frame)
        self.price_settings_frame.grid(row=0, column=0, sticky="ew", padx=40, pady=(20, 10))

        ctk.CTkLabel(main_frame, text="Загальний фінансовий підсумок",
                     font=("Times New Roman", 32, "bold"),
                     text_color=self.main_color).grid(row=1, column=0, pady=(30, 10))

        self.summary_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        self.summary_frame.grid(row=2, column=0, sticky="nsew", padx=40, pady=(10, 40))
        self.summary_frame.grid_columnconfigure(0, weight=1)

        self.update_total_funds()

    def update_total_funds(self):
        if not hasattr(self, 'summary_frame'): return

        for widget in self.summary_frame.winfo_children(): widget.destroy()

        funds_raised, total_collected_kg, total_waste_amounts = self.calculate_total_funds()

        if total_collected_kg == 0:
            ctk.CTkLabel(self.summary_frame, text="Записи відсутні.",
                         font=("Times New Roman", 18), text_color=self.secondary_text).pack(pady=40)
            return

        ctk.CTkLabel(self.summary_frame, text=f"{funds_raised:.2f} ₴",
                     font=("Times New Roman", 72, "bold"), text_color="#1E88E5").pack(pady=(20, 10))
        ctk.CTkLabel(self.summary_frame, text="Загальний фінансовий еквівалент",
                     font=("Times New Roman", 24, "bold"), text_color=self.text_color).pack(pady=(0, 30))

        details_text = f"Загальна зібрана маса: {total_collected_kg:.2f} кг"
        ctk.CTkLabel(self.summary_frame, text=details_text,
                     font=("Times New Roman", 18), text_color=self.secondary_text).pack(pady=(10, 10), padx=20)

        detail_frame = ctk.CTkFrame(self.summary_frame, fg_color="transparent")
        detail_frame.pack(pady=10)

        for i, (waste_type, amount) in enumerate(total_waste_amounts.items()):
            if amount > 0:
                price = self.waste_prices.get(waste_type, 0.0)
                value = amount * price
                detail_line = ctk.CTkFrame(detail_frame, fg_color="transparent")
                detail_line.pack(fill="x", pady=2, padx=10)
                ctk.CTkLabel(detail_line, text=f"• {waste_type}: {amount:.2f} кг (по {price:.2f} ₴/кг) = ",
                             font=("Times New Roman", 16), text_color=self.text_color).pack(side="left")
                ctk.CTkLabel(detail_line, text=f"{value:.2f} ₴",
                             font=("Times New Roman", 16, "bold"), text_color=self.main_color).pack(side="left")

    def update_stats_tab(self, selected_waste_type):
        for widget in self.class_stats_widget.winfo_children(): widget.destroy()
        for widget in self.student_stats_widget.winfo_children(): widget.destroy()
        self.render_class_stats(selected_waste_type)
        self.render_student_stats(selected_waste_type)

    def update_stats(self):
        selected_waste_type_stats = self.stats_waste_type_optionmenu.get()
        if not selected_waste_type_stats or selected_waste_type_stats not in self.waste_types:
            selected_waste_type_stats = self.waste_types[0]
        self.update_stats_tab(selected_waste_type_stats)

        # Оновлення дашборда
        selected_waste_type_dashboard = self.dashboard_waste_type_optionmenu.get()
        if not selected_waste_type_dashboard or selected_waste_type_dashboard not in self.waste_types:
            selected_waste_type_dashboard = self.waste_types[0]
        self.update_dashboard_tab(selected_waste_type_dashboard)

        self.update_total_funds()

    def update_timer_loop(self):
        if not self.running: return
        # Оновлюємо тільки для 'Аналітика'
        if hasattr(self, 'countdown_label_stats') and self.countdown_label_stats:
            first_record_timestamp = self.db.get_first_record_timestamp()
            if first_record_timestamp:
                start_time = datetime.datetime.fromisoformat(first_record_timestamp)
                time_elapsed = datetime.datetime.now() - start_time
                days = time_elapsed.days
                hours, remainder = divmod(time_elapsed.seconds, 3600)
                minutes, seconds = divmod(remainder, 60)
                countdown_text = f"Відлік:\n{days} дн. {hours:02d} год. {minutes:02d} хв. {seconds:02d} сек."
            else:
                countdown_text = "Відлік:\n0 дн. 00 год. 00 хв. 00 сек."

            try:
                self.countdown_label_stats.configure(text=countdown_text)
            except Exception:
                pass

        self.timer_id = self.after(1000, self.update_timer_loop)

    def render_class_stats(self, waste_type):
        weekly_stats = self.db.get_weighted_class_stats(waste_type=waste_type)

        ctk.CTkLabel(self.class_stats_widget, text="Топ-10 класів по загальній масі",
                     font=("Times New Roman", 20, "bold"), text_color=self.main_color).pack(pady=(20, 10))

        if not weekly_stats:
            ctk.CTkLabel(self.class_stats_widget, text=f"Немає даних для відображення.",
                         text_color=self.secondary_text).pack(pady=20)
            return
        top_10 = weekly_stats[:10]
        classes = [row[0] for row in top_10]
        amounts = [row[1] for row in top_10]
        fig, ax = plt.subplots(figsize=(8, 4))
        bg_color = self.light_dark_bg
        font_color = 'white'
        ax.bar(classes, amounts, color=self.main_color, zorder=3)

        ax.set_title("Збір по класах", fontsize=14, pad=15, color=font_color,
                     fontname='Times New Roman')

        ax.set_ylabel("Маса (кг)", fontsize=12, color=font_color, fontname='Times New Roman')
        ax.set_xlabel("Клас/група", fontsize=12, color=font_color, fontname='Times New Roman')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['bottom'].set_color(font_color)
        ax.spines['left'].set_color(font_color)
        ax.grid(axis='y', linestyle='--', alpha=0.5, zorder=0, color=self.secondary_text)
        fig.patch.set_facecolor(bg_color)
        ax.set_facecolor(bg_color)
        ax.tick_params(colors=font_color)
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=self.class_stats_widget)
        canvas_widget = canvas.get_tk_widget()
        canvas_widget.pack(fill=ctk.BOTH, expand=True, padx=10, pady=5)
        plt.close(fig)

    def render_student_stats(self, waste_type):
        weekly_stats = self.db.get_weighted_student_stats(waste_type=waste_type)

        ctk.CTkLabel(self.student_stats_widget, text="Топ-10 учнів по загальній масі",
                     font=("Times New Roman", 20, "bold"), text_color=self.main_color).pack(pady=(20, 10))

        if not weekly_stats:
            ctk.CTkLabel(self.student_stats_widget, text=f"Немає даних для відображення.",
                         text_color=self.secondary_text).pack(pady=20)
            return
        top_10 = weekly_stats[:10]
        tree_frame = ctk.CTkFrame(self.student_stats_widget, fg_color="transparent")
        tree_frame.pack(fill="x", padx=10, pady=10)

        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background=self.dark_bg, foreground="white", fieldbackground=self.dark_bg,
                        font=('Times New Roman', 14), borderwidth=0)
        style.map('Treeview', background=[('selected', self.hover_color)])
        style.configure("Treeview.Heading", background=self.main_color, foreground="white",
                        font=('Times New Roman', 14, 'bold'), borderwidth=0)
        style.layout('Treeview.Heading', [('Treeview.Heading.cell', {'sticky': 'nswe'}),
                                          ('Treeview.Heading.image', {'side': 'right', 'sticky': ''}),
                                          ('Treeview.Heading.text', {'sticky': 'we'})])
        style.configure("Treeview.Heading", padding=[5, 10])

        tree = ttk.Treeview(tree_frame, columns=("Rank", "Student", "Class", "Amount"), show="headings")
        tree.heading("Rank", text="№", anchor='center')
        tree.heading("Student", text="Учень/учениця", anchor='w')
        tree.heading("Class", text="Клас", anchor='center')
        tree.heading("Amount", text=f"Загальна маса (кг)", anchor='center')
        tree.column("Rank", width=40, anchor='center')
        tree.column("Student", width=250, anchor='w')
        tree.column("Class", width=100, anchor='center')
        tree.column("Amount", width=150, anchor='center')

        for i, (student, cls, amount) in enumerate(top_10):
            tree.insert("", "end", values=(i + 1, student, cls, f"{amount:.2f}"))
        tree.pack(fill="x", padx=10, pady=10)

    # --- ЛОГІКА ОНОВЛЕННЯ ДАШБОРДА (ОДИН ГРАФІК) ---
    def update_dashboard_tab(self, selected_waste_type=None):
        if selected_waste_type is None:
            selected_waste_type = self.dashboard_waste_type_optionmenu.get()

        for widget in self.dashboard_frame.winfo_children():
            widget.destroy()

        if not self.db.get_first_record_timestamp():
            ctk.CTkLabel(self.dashboard_frame, text="Немає даних для відображення дашбордів.",
                         font=("Times New Roman", 18)).grid(row=0, column=0, padx=20, pady=40, sticky="n")
            return

        self.create_single_dashboard(self.dashboard_frame, selected_waste_type)

    def create_single_dashboard(self, parent_frame, waste_type):
        """Створює єдиний великий пончиковий графік для обраного типу відходів."""

        stats = self.db.get_weighted_class_stats(waste_type)

        for widget in parent_frame.winfo_children():
            widget.destroy()

        fig, ax = plt.subplots(figsize=(10, 10))
        bg_color = self.light_dark_bg
        font_color = 'white'

        fig.patch.set_facecolor(bg_color)
        ax.set_facecolor(bg_color)

        if not stats:
            ax.text(0.5, 0.5, f"Немає даних", ha='center', va='center', fontsize=20,
                    color=self.secondary_text, fontname='Times New Roman')
            ax.axis('off')

        else:

            # Логіка "Інші"
            if len(stats) > 8:
                top_stats = stats[:8]
                other_amount = sum(row[1] for row in stats[8:])
                amounts = [row[1] for row in top_stats] + [other_amount]
                labels = [row[0] for row in top_stats] + ["Інші"]
            else:
                amounts = [row[1] for row in stats]
                labels = [row[0] for row in stats]

            total_val = sum(amounts)
            if total_val == 0:
                ax.text(0.5, 0.5, "Сума 0 кг", ha='center', va='center', color='gray')
                ax.axis('off')
            else:
                colors = plt.cm.get_cmap('viridis_r')(np.linspace(0.2, 0.9, len(amounts)))

                wedges, texts, autotexts = ax.pie(amounts, labels=labels, autopct='%1.1f%%', startangle=90,
                                                  colors=colors, pctdistance=0.85,
                                                  textprops={'fontsize': 14, 'color': font_color,
                                                             'fontname': 'Times New Roman'})

                centre_circle = plt.Circle((0, 0), 0.75, fc=bg_color)
                ax.add_artist(centre_circle)
                ax.axis('equal')

                ax.text(0, 0,
                        f"Загальна маса: {total_val:.1f} кг",
                        ha='center', va='center', fontsize=18, fontweight='bold', color=self.text_color,
                        fontname='Times New Roman')



        fig.tight_layout(rect=[0, 0.05, 1, 1.0])
        canvas = FigureCanvasTkAgg(fig, master=parent_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        plt.close(fig)

    def create_combined_dashboard(self, parent_or_folder_path, total_waste_amounts, is_export=False,
                                  custom_filename=None):

        if not is_export:
            # Для інтерактивного відображення просто викликаємо оновлення одного графіка
            self.update_dashboard_tab(self.dashboard_waste_type_optionmenu.get())
            return

        # Виклик функції експорту для A4
        self.create_dashboards_grid_image(custom_filename)
        return True