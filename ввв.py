"""Голосовое управление Dota 2: офлайн-распознавание (Vosk) + очередь команд.

Установка:  pip install vosk sounddevice pynput
Запуск:     python voice_dota.py
"""
import json
import queue
import threading
import time

from pynput import keyboard, mouse

# Пауза между командами в очереди (сек). Увеличьте, если следующий спелл
# прерывает каст предыдущего.
CAST_DELAY = 0.6
KEY_HOLD = 0.03
SAMPLE_RATE = 16000
BLOCK = 1600  # 0.1 сек звука

ORDINALS = {1: ["первый"], 2: ["второй"], 3: ["третий"],
            4: ["четвертый", "четвёртый"], 5: ["пятый"], 6: ["шестой"]}
SPELL_WORDS = ["спел", "спелл", "скилл", "скил"]
SPELL_KEYS = {1: "q", 2: "w", 3: "e", 4: "d", 5: "f", 6: "r"}


def build_commands():
    """Словарь: фраза -> клавиша ('rclick' = правая кнопка мыши)."""
    commands = {}
    for n, variants in ORDINALS.items():
        for o in variants:
            for word in SPELL_WORDS:
                commands[f"{o} {word}"] = SPELL_KEYS[n]
            for word in ("предмет", "слот"):
                commands[f"{o} {word}"] = str(n)
    for phrases, key in [
        (["ульта", "ульт"], "r"),
        (["атака", "ударить", "бей"], "a"),
        (["идти", "иди"], "rclick"),
        (["нейтралка", "нейтральный предмет"], "6"),
        (["телепорт", "тп", "тэ пэ"], "5"),
    ]:
        for p in phrases:
            commands[p] = key
    return commands


COMMANDS = build_commands()
MAX_WORDS = max(len(p.split()) for p in COMMANDS)


def parse(text):
    """Находит все команды в тексте по порядку: [(фраза, клавиша), ...]."""
    words = text.lower().split()
    found, i = [], 0
    while i < len(words):
        for size in range(MAX_WORDS, 0, -1):
            phrase = " ".join(words[i:i + size])
            if phrase in COMMANDS:
                found.append((phrase, COMMANDS[phrase]))
                i += size
                break
        else:
            i += 1
    return found


class Streamer:
    """Отдаёт каждую команду один раз, не дожидаясь конца фразы."""

    def __init__(self):
        self.sent = 0

    def feed(self, text, final):
        found = parse(text)
        new = found[self.sent:]
        self.sent = 0 if final else max(self.sent, len(found))
        return new


def press(key, kb, ms):
    if key == "rclick":
        ms.click(mouse.Button.right, 1)
        return
    kb.press(key)
    time.sleep(KEY_HOLD)
    kb.release(key)


def worker(actions):
    kb, ms = keyboard.Controller(), mouse.Controller()
    while True:
        phrase, key = actions.get()
        print(f"▶ {phrase} [{key}]   в очереди: {actions.qsize()}")
        press(key, kb, ms)
        time.sleep(CAST_DELAY)


def main():
    import sounddevice as sd
    from vosk import KaldiRecognizer, Model, SetLogLevel

    SetLogLevel(-1)
    print("Загрузка модели (первый запуск скачает её, нужен интернет)...")
    model = Model(lang="ru")
    # Ограниченный словарь: быстрее и точнее, чем обычная диктовка
    grammar = json.dumps(list(COMMANDS) + ["[unk]"], ensure_ascii=False)
    rec = KaldiRecognizer(model, SAMPLE_RATE, grammar)

    audio, actions = queue.Queue(), queue.Queue()
    threading.Thread(target=worker, args=(actions,), daemon=True).start()
    streamer = Streamer()

    def on_audio(data, frames, time_info, status):
        audio.put(bytes(data))

    with sd.RawInputStream(samplerate=SAMPLE_RATE, blocksize=BLOCK, dtype="int16",
                           channels=1, callback=on_audio):
        print("🟢 Слушаю. Ctrl+C для остановки.")
        while True:
            try:
                data = audio.get(timeout=0.5)  # timeout, чтобы работал Ctrl+C
            except queue.Empty:
                continue
            final = rec.AcceptWaveform(data)
            result = json.loads(rec.Result() if final else rec.PartialResult())
            for cmd in streamer.feed(result.get("text" if final else "partial", ""), final):
                actions.put(cmd)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Остановлено.")