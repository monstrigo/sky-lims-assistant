import numpy as np
import openwakeword
import sounddevice as sd
import queue
import sys
from openwakeword.model import Model

openwakeword.utils.download_models()

MODEL_PATH = "mod/skyy.onnx"
CHUNK_SIZE = 1280
SAMPLE_RATE = 16000
DEVICE_ID = 1
THRESHOLD = 0.45

audio_queue = queue.Queue()


def audio_callback(indata, frames, time, status):
    if status:
        print(f"Статус микрофона: {status}", file=sys.stderr)
    audio_queue.put(indata.copy().flatten())


def wakeword_loop(callback):
    #Основная функция для импорта.
    #callback — это функция основного скрипта on_wakeword

    # print(f"Загрузка кастомной модели: {MODEL_PATH}...")
    try:
        model = Model(
            wakeword_models=[MODEL_PATH],
            inference_framework="onnx"
        )
    except Exception as e:
        # print(f"Ошибка загрузки модели: {e}")
        return

    # print(f"Модель загружена. Микрофон #{DEVICE_ID}")

    # Открываем поток
    stream = sd.InputStream(
        device=DEVICE_ID,
        channels=1,
        samplerate=SAMPLE_RATE,
        blocksize=CHUNK_SIZE,
        dtype='int16',
        callback=audio_callback
    )

    with stream:
        try:
            while True:
                audio_frame = audio_queue.get()
                prediction = model.predict(audio_frame)
                conf = list(prediction.values())[0]

                # Отладка в консоль
                # sys.stdout.write(f"\rЧеткость произношения: {conf:.4f}")
                # sys.stdout.flush()

                if conf > THRESHOLD:
                    # print(f"\nАКТИВАЦИЯ! ({conf:.2f})")

                    # Перед вызовом STT очищает очередь и сбрасывает модель
                    with audio_queue.mutex:
                        audio_queue.queue.clear()
                    model.reset()

                    # Выход внешней функции on_wakeword
                    callback()

                    # print("\nПродолжаю слушать...")

        except KeyboardInterrupt:
            print("\nОстановка...")


# для тестового запуска
if __name__ == "__main__":
    def test_callback():
        print("Тестовое срабатывание!")


    wakeword_loop(test_callback)