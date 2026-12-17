import vosk
import sys
import sounddevice as sd
import queue
import json
import time

vosk.SetLogLevel(-1)

model_path = "model"  # путь к папке с моделью Vosk
samplerate = 16000
device = 1

q = queue.Queue()
model = vosk.Model(model_path)


def q_callback(indata, frames, time, status):
    if status:
        print(status, file=sys.stderr)
    q.put(bytes(indata))


def recognize_once():
    #Слушает одну фразу и возвращает её текстом.

    # Очистка очереди от старых шумов перед записью
    with q.mutex:
        q.queue.clear()

    try:
        with sd.RawInputStream(samplerate=samplerate, blocksize=8000, device=device,
                               dtype='int16', channels=1, callback=q_callback):
            rec = vosk.KaldiRecognizer(model, samplerate)

            start = time.time()
            while time.time() - start < 5:
                data = q.get()
                if rec.AcceptWaveform(data):
                    result = json.loads(rec.Result())
                    return result['text']

    except Exception as e:
        # print(f"Ошибка в модуле STT: {e}")
        return ""