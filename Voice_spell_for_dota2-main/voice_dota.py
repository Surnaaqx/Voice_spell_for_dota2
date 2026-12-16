"""Голосовое управление Dota 2: офлайн-распознавание (Vosk) + очередь команд.

Установка:  pip install vosk sounddevice pynput
Запуск:     python voice_dota.py
"""
import json
import queue
import sys
import threading
import time

from pynput import keyboard, mouse

import config
import winkeys

KEY_HOLD = 0.05
SAMPLE_RATE = 16000
BLOCK = 1600  # 0.1 сек звука


def parse(text, commands):
    """Находит все команды в тексте по порядку: [(фраза, клавиша), ...]."""
    words = text.lower().split()
    longest = max(len(p.split()) for p in commands)
    found, i = [], 0
    while i < len(words):
        for size in range(longest, 0, -1):
            phrase = " ".join(words[i:i + size])
            if phrase in commands:
                found.append((phrase, commands[phrase]))
                i += size
                break
        else:
            i += 1
    return found


class Streamer:
    """Отдаёт каждую команду один раз, не дожидаясь конца фразы."""

    def __init__(self, commands):
        self.commands = commands
        self.sent = 0

    def feed(self, text, final):
        found = parse(text, self.commands)
        new = found[self.sent:]
        self.sent = 0 if final else max(self.sent, len(found))
        return new


def run_action(action, kb, ms, gap, cast_gap):
    """Выполняет клавишу или комбо по шагам."""
    steps = action.split()
    paused = True  # перед первой клавишей не ждём
    for i, step in enumerate(steps):
        pause = config.PAUSE.fullmatch(step)
        if pause:
            time.sleep(float(pause[1]))
        else:
            if not paused:
                # последняя клавиша комбо = применение способности
                time.sleep(cast_gap if i == len(steps) - 1 else gap)
            press(step, kb, ms)
        paused = bool(pause)


def press(action, kb, ms):
    if action == "rclick":
        ms.click(mouse.Button.right, 1)
        return
    if sys.platform == "win32" and action in winkeys.SCAN:
        winkeys.send(action)
        time.sleep(KEY_HOLD)
        winkeys.send(action, up=True)
        return
    key = action if len(action) == 1 else getattr(keyboard.Key, action)
    kb.press(key)
    time.sleep(KEY_HOLD)
    kb.release(key)


def worker(actions, delay, gap, cast_gap):
    kb, ms = keyboard.Controller(), mouse.Controller()
    while True:
        phrase, key = actions.get()
        print(f"▶ {phrase} [{key}]   в очереди: {actions.qsize()}")
        try:
            run_action(key, kb, ms, gap, cast_gap)
        except Exception as e:  # ошибка не должна останавливать очередь
            print(f"⚠ Не удалось нажать [{key}]: {e}")
        time.sleep(delay)


def main():
    import sounddevice as sd
    from vosk import KaldiRecognizer, Model, SetLogLevel

    cfg = config.load()
    hero = sys.argv[1].lower() if len(sys.argv) > 1 else cfg["active"]
    if hero != "default" and hero not in cfg["heroes"]:
        raise SystemExit(f"Нет героя '{hero}' в config.json")

    SetLogLevel(-1)
    print("Загрузка модели (первый запуск скачает её, нужен интернет)...")
    model = Model(lang="ru")

    def make_recognizer(name):
        commands = config.commands_for(cfg, name)
        unknown = sorted({w for p in commands for w in p.split()
                          if model.vosk_model_find_word(w) < 0})
        if unknown:
            print("⚠ Модель не знает слов (замените их в config):", ", ".join(unknown))
        # Ограниченный словарь: быстрее и точнее, чем обычная диктовка
        grammar = json.dumps(list(commands) + ["[unk]"], ensure_ascii=False)
        print(f"🟢 Слушаю. Профиль: {name}")
        return KaldiRecognizer(model, SAMPLE_RATE, grammar), Streamer(commands)

    audio, actions = queue.Queue(), queue.Queue()
    threading.Thread(target=worker, args=(actions, *(cfg.get(k, config.DELAYS[k])
                                                    for k in ("cast_delay", "combo_gap", "cast_gap"))), daemon=True).start()

    def on_audio(data, frames, time_info, status):
        audio.put(bytes(data))

    with sd.RawInputStream(samplerate=SAMPLE_RATE, blocksize=BLOCK, dtype="int16",
                           channels=1, callback=on_audio):
        rec, streamer = make_recognizer(hero)
        while True:
            try:
                data = audio.get(timeout=0.5)  # timeout, чтобы работал Ctrl+C
            except queue.Empty:
                continue
            final = rec.AcceptWaveform(data)
            result = json.loads(rec.Result() if final else rec.PartialResult())
            for phrase, action in streamer.feed(result.get("text" if final else "partial", ""), final):
                if action.startswith("hero:"):
                    rec, streamer = make_recognizer(action[5:])
                    break
                actions.put((phrase, action))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Остановлено.")