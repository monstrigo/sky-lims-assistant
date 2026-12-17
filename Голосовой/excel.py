from openpyxl import load_workbook
import subprocess
import os
import time
from datetime import datetime
import getpass

def check_name_exists(search_name, file_path='тест.xlsx'):
    try:
        wb = load_workbook(file_path, data_only=True)
        ws = wb.active
        for row in range(1, ws.max_row + 1):
            cell_value = ws.cell(row, column=1).value
            if cell_value and str(cell_value).strip().lower() == str(search_name).strip().lower():
                return True
        return False
    except Exception as e:
        # print(f"Ошибка проверки Excel: {e}")
        return False
def save_to_excel(data, file_path='тест.xlsx'):
    subprocess.call("taskkill /f /im excel.exe >nul 2>nul", shell=True)
    # subprocess.call("taskkill /f /im excel.exe", shell=True)
    time.sleep(0.5)
    wb = load_workbook(file_path)
    ws = wb.active
    search_name = data['name']
    search_value = data['value']

    found = False
    for row in range(1, ws.max_row + 1):
        if ws.cell(row, column=1).value == search_name:
            ws.cell(row, column=2).value = search_value
            current_time = datetime.now().strftime("%d.%m.%Y %H:%M:%S")  # Формат: день.месяц.год часы:минуты:секунды
            username = getpass.getuser()  # Получаем имя пользователя Windows

            ws.cell(row, column=3).value = current_time  # Пишем время в 3 колонку
            ws.cell(row, column=4).value = username
            # print(f'Нашел {search_name}, записал {search_value}')
            found = True
            break
    if not found:
        print('Нет такой позиции')

    wb.save(file_path)
    subprocess.Popen(f'start excel.exe "{file_path}"', shell=True)
