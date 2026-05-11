import speech_recognition as sr
from pynput import keyboard, mouse
import time

# --- Инициализация контроллеров ---
keyboard_controller = keyboard.Controller()
mouse_controller = mouse.Controller()


def listen_for_command():
    """Шаг 1: Ожидает команду от микрофона."""
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("\n" + "=" * 50)
        print("🟢 АКТИВНОЕ ПРОСЛУШИВАНИЕ. Говорите команду...")
        r.adjust_for_ambient_noise(source, duration=0.1)
        try:
            # Ждём до 4 секунд на ожидание, но даем самой команде до 8 секунд
            audio = r.listen(source, timeout=4, phrase_time_limit=8)
        except sr.WaitTimeoutError:
            print("⌛️ Время ожидания истекло. Повторите попытку.")
            return None

    try:
        # Распознавание речи через Google API (требует интернет!)
        text = r.recognize_google .lower()
        print(f"\n✅ Успешно распознано: {text}")
        return text
    except sr.UnknownValueError:
        print("❌ Не удалось распознать речь. Попробуйте повторить.")
        return None
    except sr.RequestError as e:
        print(f"❌ Ошибка запроса Google Speech Recognition; проверьте интернет и API ключи. {e}")
        return None


def execute_command(text):
    """Шаг 2 и 3: Обрабатывает текст, определяет макрос и выполняет действия."""
    if text is None or not text:
        print("--- Нет команды для выполнения ---")
        return "Некорректный или пустой запрос."

    # --- БЛОК ВЫПОЛНЕНИЯ КОМАНД (Порядок может иметь значение!) ---

    # 1. УЛЬТА / ШЕСТОЙ СПЕЛ (Приоритет, потому что это часто самая важная команда)
    if any(keyword in text for keyword in ["ульта", "шестой spell", "шестой скилл"]):
        print("⚙️ Выполнение макроса: УЛЬТ!")
        # Имитация нажатия клавиши R для ульты (замените 'r' на нужную вам букву)
        keyboard_controller.press('r')
        time.sleep(0.1)
        keyboard_controller.release('r')
        return "🔥 УЛЬТА АКТИВИРОВАНА!"

    elif any(keyword in text for keyword in ["атака", "ударить", "бей"]):
        print("⚙️ Выполнение макроса: АТАКА...")
        keyboard_controller.press('a')
        time.sleep(0.1)
        keyboard_controller.release("a")
        return "⚔️ Атака выполнена!"
    elif any(keyword in text for keyword in ["идти","мов"]):
        print("⚙️ Выполнение макроса: Идти...")
        mouse_controller.click(mouse.Button.right, 1)
        return "⚔️ Атака выполнена!"
    elif any(keyword in text for keyword in ["первый сп", "первый скилл"]):
        print("⚙️ Выполнение макроса: Первый спел...")
        keyboard_controller.press('q')
        time.sleep(0.1)
        keyboard_controller.release('q')
        return "✨ Первый спел активирован!"

    elif any(keyword in text for keyword in ["второй сп", "второй скилл"]):
        print("⚙️ Выполнение макроса: Второй спел...")
        keyboard_controller.press('w')
        time.sleep(0.1)
        keyboard_controller.release('w')
        return "✨ Второй спел активирован!"

    elif any(keyword in text for keyword in ["третий сп", "третий скилл"]):
        print("⚙️ Выполнение макроса: Третий спел...")
        keyboard_controller.press('e')
        time.sleep(0.1)
        keyboard_controller.release('e')
        return "✨ Третий спел активирован!"

    elif any(keyword in text for keyword in ["четвёртый сп", "четвёртый скилл"]):
        print("⚙️ Выполнение макроса: Четвёртый спел...")
        keyboard_controller.press('d')  # Избегаем конфликта с ультой, если не надо
        time.sleep(0.1)
        keyboard_controller.release('d')
        return "✨ Четвёртый спел активирован!"
    elif any(keyword in text for keyword in ["пятый сп", "пятый скилл"]):
        print("⚙️ Выполнение макроса: Пятый спел...")
        keyboard_controller.press("f")  # Избегаем конфликта с ультой, если не надо
        time.sleep(0.1)
        keyboard_controller.release("f")
        return "✨ Пятый спел активирован!"
    # ... Добавляйте остальные скиллы (пятый, шестой и т.д.) по этой схеме
    elif any(keyword in text for keyword in ["первый предмет", "первый слот"]):
        print("⚙️ Выполнение макроса: Первый предмет...")
        keyboard_controller.press("1")  # Избегаем конфликта с ультой, если не надо
        time.sleep(0.1)
        keyboard_controller.release("1")
        return "✨ Первый предмет активирован!"
    elif any(keyword in text for keyword in ["второй предмет", "второй слот"]):
        print("⚙️ Выполнение макроса: Второй предмет...")
        keyboard_controller.press("2")  # Избегаем конфликта с ультой, если не надо
        time.sleep(0.1)
        keyboard_controller.release("2")
        return "✨ Второй предмет активирован!"
    elif any(keyword in text for keyword in ["третий предмет", "третий слот"]):
        print("⚙️ Выполнение макроса: третий предмет...")
        keyboard_controller.press("3")  # Избегаем конфликта с ультой, если не надоr123qwqqqwed
        time.sleep(0.1)
        keyboard_controller.release("3")
        return "✨ Третий предмет активирован!"
    elif any(keyword in text for keyword in ["четвёртый предмет", "четвёртый слот"]):
        print("⚙️ Выполнение макроса: Четвёртый предмет...")
        keyboard_controller.press("4")  # Избегаем конфликта с ультой, если не надоr123qwqqqwed
        time.sleep(0.1)
        keyboard_controller.release("4")
        return "✨ Четвёртый предмет активирован!"
    elif any(keyword in text for keyword in ["пятый предмет", "пятый слот"]):
        print("⚙️ Выполнение макроса: Пятый предмет...")
        keyboard_controller.press("5")  # Избегаем конфликта с ультой, если не надоr123qwqqqwed
        time.sleep(0.1)
        keyboard_controller.release("5")
        return "✨ Пятый предмет активирован!"
    elif any(keyword in text for keyword in ["шестой предмет", 'шестой слот']):
        print("⚙️ Выполнение макроса: Шестой предмет...")
        keyboard_controller.press("6")  # Избегаем конфликта с ультой, если не надоr123qwqqqwed
        time.sleep(0.1)
        keyboard_controller.release("6")
        return "✨ Шестой предмет активирован!"
    elif any(keyword in text for keyword in ["нейтралка", "нейтральный предмет"]):
        print("⚙️ Выполнение макроса: Нейтральный предмет...")
        keyboard_controller.press("n")  # Избегаем конфликта с ультой, если не надоr123qwqqqwed
        time.sleep(0.1)
        keyboard_controller.release("n")
        return "✨ Нейтральный предмет активирован!"
    elif any(keyword in text for keyword in ["тп", "телепорт"]):
        print("⚙️ Выполнение макроса: Телепорт...")
        keyboard_controller.press("t")  # Избегаем конфликта с ультой, если не надоr123qwqqqwedtn1wee26ntnqwedfrq
        time.sleep(0.1)
        keyboard_controller.release("t")
        return "✨ телепорт активирован!"
    # 3. НЕИЗВЕСТНАЯ КОМАНДА
    else:
        print("--- Нет соответствующей команды в базе знаний ---")
        return "Неизвестное действие."


def main_loop():
    """Главный цикл, который непрерывно ждёт и обрабатывает команды."""
    print("\n" + "=" * 60)
    print("🌟 АССИСТЕНТ ГОТОВ К РАБОТЕ. Нажмите Ctrl+C для остановки.")
    print("=" * 60)

    while True:
        try:
            # Шаг 1: Ждём команду от пользователя
            command_text = listen_for_command()

            if command_text is not None:
                # Шаг 2 и 3: Обрабатываем текст и выполняем макрос немедленно
                result = execute_command(command_text)
                print(f"\n✨ [РЕЗУЛЬТАТ]: {result}")

            # Короткая пауза перед следующим циклом, чтобы система успела "отдохнуть"
            time.sleep(1)

        except KeyboardInterrupt:
            print("\n\n👋 Система остановлена пользователем.")
            break
        except Exception as e:
            print(f"\n[КРИТИЧЕСКАЯ ОШИБКА]: Произошла ошибка {e}. Перезапуск цикла...")
            time.sleep(2)


if __name__ == "__main__":
    main_loop()
#1wqtn