import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTableWidget,
    QVBoxLayout, QTableWidgetItem, QPushButton
)

from database import SessionLocal
from crud import *
import threading
from PySide6.QtCore import QTimer
import api_server


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Справочник LIMS")
        self.resize(1200, 700)
        self.central = QWidget()
        self.setCentralWidget(self.central)
        self.layout = QVBoxLayout(self.central)
        self.table1 = QTableWidget()
        self.table2 = QTableWidget()

        self.table1.setColumnCount(4)
        self.table1.setHorizontalHeaderLabels(["Анализ", "Статус", "Отчетное имя", "Дата регистрации"])

        self.table2.setColumnCount(5)
        self.table2.setHorizontalHeaderLabels(["Компонент", "Статус", "Прибор", "Значение", "Ед. измерения"])

        self.layout.addWidget(self.table1)
        self.layout.addWidget(self.table2)

        # Загружаем данные в первую таблицу сразу при старте
        self.load_tests_data()
        self.table1.cellClicked.connect(self.on_table1_clicked)

        self.btn_save = QPushButton("Сохранить результаты")
        self.layout.addWidget(self.btn_save)
        self.btn_save.clicked.connect(self.save_all_results)

        self.server_thread = threading.Thread(target=api_server.run_server, daemon=True)
        self.server_thread.start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check_voice_commands)
        self.timer.start(500)

    def load_tests_data(self):
        session = SessionLocal()
        try:
            tests = get_all_tests(session)
            self.table1.setRowCount(len(tests))

            for row, test in enumerate(tests):
                item = QTableWidgetItem(test.name)
                item.setData(32, test.id)
                self.table1.setItem(row, 0, item)
                if is_test_fully_filled(session, test.id):
                    status_text = "Заполнен"
                else:
                    status_text = "Не заполнен"
                self.table1.setItem(row, 1, QTableWidgetItem(status_text))
                if test.updated_at:
                    date_str = test.updated_at.strftime("%d.%m.%Y %H:%M:%S")
                else:
                    date_str = ""
                self.table1.setItem(row, 3, QTableWidgetItem(date_str))

        except Exception as e:
            print(f"Ошибка при загрузке данных: {e}")
        finally:
            session.close()

    def on_table1_clicked(self, row, column):
        item = self.table1.item(row, 0)

        if item is not None:
            test_id = item.data(32)
            self.load_components_data(test_id)

    def load_components_data(self, test_id):
        session = SessionLocal()
        try:
            components = get_component(session, test_id)
            self.table2.setRowCount(len(components))

            for row, component in enumerate(components):
                item_name = QTableWidgetItem(component['component_name'])
                item_name.setData(32, component['component_id'])
                self.table2.setItem(row, 0, item_name)
                self.table2.setItem(row, 4, QTableWidgetItem(component['unit']))
                self.table2.setItem(row, 1, QTableWidgetItem(component['status']))
                inst_text = str(component['instrument']) if component['instrument'] else ""
                self.table2.setItem(row, 2, QTableWidgetItem(inst_text))
                val_text = str(component['value']) if component['value'] is not None else ""
                self.table2.setItem(row, 3, QTableWidgetItem(val_text))

        except Exception as e:
            print(f"Ошибка при загрузке данных: {e}")
        finally:
            session.close()

    def save_all_results(self):
        current_row = self.table1.currentRow()
        test_id = self.table1.item(current_row, 0).data(32)
        session = SessionLocal()
        try:
            for row in range(self.table2.rowCount()):
                name_item = self.table2.item(row, 0)
                if not name_item:
                    continue
                component_id = name_item.data(32)
                inst_item = self.table2.item(row, 2)
                instrument = inst_item.text() if inst_item else ""
                val_item = self.table2.item(row, 3)
                value_text = val_item.text() if val_item else ""
                if value_text.strip() == "":
                    continue
                try:
                    value = float(value_text.replace(',', '.'))
                except ValueError:
                    print(f"Ошибка: '{value_text}' не является числом")
                    continue

                save_result(session, component_id, instrument, value)

            self.load_components_data(test_id)
            self.load_tests_data()
            print("Все данные сохранены!")

        except Exception as e:
            print(f"Ошибка при сохранении: {e}")
        finally:
            session.close()

    def check_voice_commands(self):
        if api_server.incoming_test_commands:
            cmd = api_server.incoming_test_commands.pop(0)
            for row in range(self.table1.rowCount()):
                item = self.table1.item(row, 0)
                if item and item.text().lower() == cmd.name.lower():
                    self.table1.selectRow(row)
                    test_id = item.data(32)
                    self.load_components_data(test_id)
                    break
            return
        if api_server.check_component_commands:
            cmd = api_server.check_component_commands.pop(0)
            exists = False
            for row in range(self.table2.rowCount()):
                item_name = self.table2.item(row, 0)
                if item_name and item_name.text().lower() == cmd.name.lower():
                    exists = True
                    break
            api_server.check_component_responses.append(exists)
        if api_server.incoming_commands:
            cmd = api_server.incoming_commands.pop(0)
            result = self.apply_voice_command(cmd.component, cmd.instruments, cmd.value)
            api_server.responses.append(result)

    def apply_voice_command(self, component_name, instruments, value_str):
        for row in range(self.table2.rowCount()):
            item_name = self.table2.item(row, 0)
            if item_name and item_name.text().lower() == component_name.lower():
                self.table2.setItem(row, 2, QTableWidgetItem(instruments))
                self.table2.setItem(row, 3, QTableWidgetItem(value_str))
                self.save_all_results()
                print(f"Вписано значение {value_str} для {component_name}")
                return True

        print(f"Компонент '{component_name}' не найден в таблице")
        return False


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())