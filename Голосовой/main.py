import configi  # Импорт конфигурации (имя ассистента, команды)
import stt  # Импорт модуля распознавания речи
import skynet  # Импорт модуля синтеза речи
from rapidfuzz import fuzz
import datetime  # моудль для работы с датой и временем
from num2words import num2words  # модуль для преобразования чисел в слова
import webbrowser  # модуль для управления браузером
import subprocess  # модуль для запуска внешних программ
import os  # модуль для работы с файловой системой
from pathlib import Path  # Path для удобной работы с путями
import platform
import wakeword  # Модуль для детекции "Скай"
from rus2num import Rus2Num
from excel import save_to_excel, check_name_exists
import warnings
import sys
from lims_api import send_to_lims, send_test_selection, check_lims_connection, check_component_exists

warnings.filterwarnings("ignore")

class NullWriter:
    def write(self, arg): pass
    def flush(self): pass

original_stdout = sys.stdout
original_stderr = sys.stderr

sys.stdout = NullWriter()
sys.stderr = NullWriter()

sys.stdout = original_stdout
sys.stderr = original_stderr

print("==========================================")
print("   СИСТЕМА ГОЛОСОВОГО УПРАВЛЕНИЯ ГОТОВА")
print("   Для активации скажите: 'Скай'")
print("==========================================")

is_dictating = False  # Флаг режима диктовки
dictation_target = None # Флаг открытого приложения
info = [] # Список информации для excel
r2n = Rus2Num()

# Приветственное сообщение
skynet.va_speak('Скайнет начал свою работу!')

# Путь к файлу диктовки на рабочем столе
DESKTOP_PATH = Path.home() / "Desktop"  # Получение пути к рабочему столу
DICTATION_FILE = DESKTOP_PATH / "dictation.txt"  # Полный путь к файлу
DICTATION_EXCEL = Path("тест.xlsx") # Полный путь к файлу

class DataEntry:
    def __init__(self):
        self.name = ""
        self.instruments = ""
        self.value = ""
        self.is_waiting_for_instruments = False
        self.is_waiting_for_value = False

data_waiting = DataEntry()

# Функция фильтрации лишних слов из команды
def filter_cmd(raw_voice: str):  # Принимает исходный текст
    cmd = raw_voice.lower()  # Приводим к нижнему регистру сразу
    # Удаление имени ассистента из команды
    for x in configi.VA_A_NAME:
        cmd = cmd.replace(x, "").strip()
    # Удаление триггерных слов (скажи, покажи и т.д.)
    for x in configi.VA_TBR:
        cmd = cmd.replace(x, "").strip()

    return cmd  # возврат очищенной команды


def recognize_cmd(cmd: str):  # Функция распознавания команды с использованием rapidfuzz
    rc = {'cmd': '', 'percent': 0}  # Инициализация результата
    for c, v in configi.VA_CMD.items():  # Перебор всех команд из конфига
        # Сравнение с каждым вариантом команды
        for x in v:
            vrt = fuzz.ratio(cmd, x)  # Расчет схожести строк
            if vrt > rc['percent']:  # Если найдено лучшее соответствие
                rc['cmd'] = c  # Сохранение имени команды
                rc['percent'] = vrt  # Сохранение процента совпадения
    # Возврат лучшего соответствия
    return rc


def execute_cmd(cmd: str):
    global is_dictating, dictation_target  # Используем глобальную переменную

    if cmd == 'help':
        # Команда помощи
        text = "Я умею: "
        text += "произносить время, "
        text += "открывать браузер, "
        text += "открывать блокнот и записывать ваши мысли, "
        text += "могу все удалить из файла, "
        text += "так же, я могу выключить или перезагрузить компьютер"
        skynet.va_speak(text)  # Озвучивание справки

    elif cmd == 'ctime':
        now = datetime.datetime.now()  # Текущее время

        hour = now.hour  # Определение правильной формы слова "час"
        if hour == 1 or hour == 21:
            hour_word = "час"
        elif 2 <= hour <= 4 or 22 <= hour <= 23:
            hour_word = "часа"
        else:
            hour_word = "часов"

        minute = now.minute  # Определение правильной формы слова "минута"
        last_digit = minute % 10
        if minute == 1 or (last_digit == 1 and minute != 11):
            minute_word = "минута"
        elif (2 <= minute <= 4) or (last_digit in (2, 3, 4) and minute not in (12, 13, 14)):
            minute_word = "минуты"
        else:
            minute_word = "минут"
        text = f"Сейчас {num2words(hour, lang='ru')} {hour_word} {num2words(minute, lang='ru')} {minute_word}"
        skynet.va_speak(text)  # Формирование и озвучивание ответа

    # Команда открытия блокнота
    elif cmd == 'open_notepad':
        is_dictating = False
        dictation_target = 'notepad'
        DICTATION_FILE.touch(exist_ok=True)  # Создание файла, если не существует
        subprocess.Popen(['notepad.exe', str(DICTATION_FILE)])  # Запуск блокнота
        skynet.va_speak("Блокнот открыт")

    elif cmd == 'open_excel':
        is_dictating = False
        dictation_target = 'excel'
        DICTATION_EXCEL.touch(exist_ok=True)
        subprocess.Popen(f'start "" "{DICTATION_EXCEL}"', shell=True)
        skynet.va_speak("Файл открыт")

    # Команда начала диктовки
    elif cmd == 'dictate':
        if dictation_target is None:
            skynet.va_speak("Нет открытых файлов.")
        elif dictation_target == 'excel':
            is_dictating = True
            skynet.va_speak("Слушаю вас. Сначала назовите название продукции")
        elif dictation_target == 'notepad':
            is_dictating = True
            skynet.va_speak("Говорите, я записываю. Скажите 'останови запись' чтобы закончить")
        elif dictation_target in ['lims', 'select_test']:
            is_dictating = True
            skynet.va_speak("Слушаю вас. Назовите компонент")

    # Команда очистки файла диктовки
    elif cmd == 'clear_dictation':
        with open(DICTATION_FILE, "w", encoding="utf-8") as file:
            file.write("")  # Очистка файла
        skynet.va_speak("Файл диктовки очищен")

    # Команда выключения компьютера
    elif cmd == 'shutdown':
        skynet.va_speak(
            f"Компьютер выключится через {num2words(20, lang='ru')} секунд. Скажите 'отмена' чтобы отменить.")
        if platform.system() == "Windows":
            subprocess.run(["shutdown", "/s", "/t", "20"])  # Команда выключения

    # Команда перезагрузки компьютера
    elif cmd == 'reboot':
        skynet.va_speak("Компьютер перезагрузится через 20 секунд. Скажите 'отмена' чтобы отменит.")
        if platform.system() == "Windows":
            subprocess.run(["shutdown", "/r", "/t", "20"])  # Команда перезагрузки

    # Команда отмены выключения
    elif cmd == 'cancel_shutdown':
        subprocess.run(["shutdown", "/a"], shell=True)
        skynet.va_speak("Отменяю выключение")

    elif cmd == 'close_notepad':
        subprocess.call("taskkill /f /im notepad.exe >nul 2>nul", shell=True)
        skynet.va_speak("Блокнот закрыт")
        if dictation_target == 'notepad':  # Сбрасываем цель диктовки, если она была активна
            is_dictating = False
            dictation_target = None

        # Команда закрытия эксель
    elif cmd == 'close_excel':
        subprocess.call("taskkill /f /im excel.exe >nul 2>nul", shell=True)
        skynet.va_speak("Эксель закрыт")
        if dictation_target == 'excel':  # Сбрасываем цель диктовки, если она была активна
            is_dictating = False
            dictation_target = None

    elif cmd == 'open_lims':
        is_dictating = False
        dictation_target = 'lims'
        skynet.va_speak("Режим справочника активирован")

    elif cmd == 'select_test':
        if check_lims_connection():
            is_dictating = True
            dictation_target = 'select_test'
            skynet.va_speak("Назовите название теста")
        else:
            skynet.va_speak("Справочник закрыт. Откройте его.")


def on_wakeword():
    # Эта функция запускается, когда openWakeWord слышит кодовое слово
    global is_dictating, dictation_target, info, data_waiting
    session_active = True
    print("\nПроснулся!")

    while session_active:
        # Распознаёт команду через stt.py (один раз)
        voice = stt.recognize_once()

        if not voice or voice.strip() == "":
            # skynet.va_speak("Не расслышал")
            session_active = False
            continue

        voice = r2n(voice)
        # print(f"Распознано: {voice}")

        # Логика режима диктовки
        if is_dictating:
            if "останови запись" in voice.lower():
                is_dictating = False  # Если сказано "стоп" - выключение режима
                dictation_target = None  # Сбрасываем цель
                skynet.va_speak("Диктовка завершена")# Озвучивание подтверждения
                # print(info)
                continue
            if "отмена" in voice.lower():
                data_waiting = DataEntry()
                skynet.va_speak("Отменено. Говорите новое название")
                continue
            if "повтори" in voice.lower():
                if data_waiting.is_waiting_for_value:
                    skynet.va_speak(f"Жду значение для {data_waiting.name}")
                else:
                    skynet.va_speak("Говорите название")
                continue
            elif dictation_target == 'select_test':
                success = send_test_selection(voice)
                if success:
                    skynet.va_speak(f"Тест {voice} выбран")
                    dictation_target = 'lims'
                else:
                    skynet.va_speak("Справочник не запущен. Откройте его.")

                is_dictating = False
                continue
            elif dictation_target == 'notepad':
                with open(DICTATION_FILE, "a", encoding="utf-8") as file:  # Открытие файла
                    file.write(voice + "\n")  # Запись текста
                # Закрытие и повторное открытие блокнота для обновления
                subprocess.call("taskkill /f /im notepad.exe >nul 2>nul", shell=True)  # Закрытие
                subprocess.Popen(['notepad.exe', str(DICTATION_FILE)])  # Открытие
                continue
            elif dictation_target == 'excel':
                if data_waiting.is_waiting_for_value:
                    data_waiting.value = voice
                    # Сохраняем пару (название, значение)
                    info.append({
                        'name': data_waiting.name,
                        'value': data_waiting.value
                    })
                    save_to_excel({'name': data_waiting.name, 'value': data_waiting.value}, DICTATION_EXCEL)
                    # print(f"Сохранено: {data_waiting.name} = {data_waiting.value}")
                    skynet.va_speak(f"Значение {data_waiting.value} для {data_waiting.name} сохранено")
                    info = []
                    data_waiting = DataEntry()  # Сброс
                else:
                    # Это название (может быть несколько слов)
                    if check_name_exists(voice, DICTATION_EXCEL):
                        data_waiting.name = voice
                        data_waiting.is_waiting_for_value = True
                        skynet.va_speak(f"Принято. Теперь скажите значение для {voice}")
                    else:
                        skynet.va_speak("Такой продукции нет.")
                continue
            elif dictation_target == 'lims':
                if data_waiting.is_waiting_for_value:
                    data_waiting.value = voice
                    success = send_to_lims({'name': data_waiting.name, 'instrument': data_waiting.instruments, 'value': data_waiting.value})
                    if success:
                        safe_value = str(data_waiting.value).replace('.', ' точка ')
                        skynet.va_speak(f"Значение {safe_value}, прибора {data_waiting.instruments} для {data_waiting.name} отправлено")
                    else:
                        skynet.va_speak(f"Ошибка отправки")
                    data_waiting = DataEntry()
                elif data_waiting.is_waiting_for_instruments:
                    data_waiting.instruments = voice
                    data_waiting.is_waiting_for_instruments = False
                    data_waiting.is_waiting_for_value = True
                    skynet.va_speak(f"Прибор {voice} принят. Теперь назовите значение")
                else:
                    if check_component_exists(voice):
                        data_waiting.name = voice
                        data_waiting.is_waiting_for_instruments = True
                        skynet.va_speak(f"Принято. Теперь назовите прибор {voice}")
                    else:
                        skynet.va_speak(f"Компонент {voice} не найден в таблице")
                continue

        cmd_processed = filter_cmd(voice)
        cmd = recognize_cmd(cmd_processed)

        if cmd['cmd'] in configi.VA_CMD.keys() and cmd['percent'] > 50:
            execute_cmd(cmd['cmd'])
        else:
            if voice.strip():
                skynet.va_speak("Что?")

if __name__ == "__main__":
    # Запускаем бесконечный цикл детектора из wakeword.py
    # Передаем в него функцию on_wakeword
    wakeword.wakeword_loop(on_wakeword)