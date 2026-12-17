import torch # PyTorch для работы с нейронными сетями
import sounddevice as sd # sounddevice для воспроизведения аудио
import time # time для работы с задержками

language = 'ru' # Установка языка для синтеза речи
model_id = 'v5_5_ru' # Идентификатор модели Silero TTS
sample_rate = 48000  # Частота дискретизации аудио
speaker = 'baya' # Выбор голоса(женщина)
put_accent = True # Включение автоматической расстановки ударений
put_yo = True # Включение автоматической замены "е" на "ё" где нужно
device = torch.device('cpu') # Указание использовать CPU / GPU

torch.hub.set_dir("C:/cache/torch/hub") # Установка пути для кеширования моделей PyTorch Hub
# Загрузка модели Silero TTS
model, _ = torch.hub.load(repo_or_dir='snakers4/silero-models', # Репозиторий моделей
                                     model='silero_tts', # Название модели
                                     language=language, # Язык модели
                                     speaker=model_id) # Идентификатор голоса
model.to(device) # Перенос модели на выбранное устройство

# Функция для озвучивания текста
def va_speak(what: str): # Принимает строку `what` для озвучивания
    audio = model.apply_tts(text=what+"..", # Генерация аудио из текста и добавление ".." для естественной паузы
                            speaker=speaker,  # Используемый голос
                            sample_rate=sample_rate, # Частота дискретизации
                            put_accent=put_accent, # Учитывать ударения
                            put_yo=put_yo)  # Учитывать букву "ё"

    sd.play(audio, sample_rate * 1.05) # Воспроизведение аудио с ускорением в 5%
    time.sleep((len(audio) / sample_rate) + 0.5) # Задержка для завершения воспроизведения
    sd.stop() # Остановка аудиопотока
# sd.play(audio, sample_rate)
# time.sleep(len(audio) / sample_rate)
# sd.stop()