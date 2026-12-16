"""Меню для настройки героев, клавиш и фраз.  Запуск: python config_manager.py"""
import config


def ask(text):
    return input(text).strip().lower()


def ask_list(text):
    return [config.norm(p) for p in input(text).split(",") if p.strip()]


def show(bindings):
    if not bindings:
        print("  (пусто)")
    for key, phrases in bindings.items():
        print(f"  [{key}]  {', '.join(phrases)}")


def edit_bindings(title, bindings, cfg):
    while True:
        print(f"\n=== {title} ===")
        show(bindings)
        choice = ask("1 добавить фразы, 2 удалить фразу, 0 назад: ")
        if choice == "0":
            return
        if choice == "1":
            key = ask("Клавиша (q, z, space, f1, rclick...): ")
            if not config.valid_key(key):
                print("Неизвестная клавиша")
                continue
            for p in ask_list("Фразы через запятую: "):
                remove_phrase(bindings, p)  # у фразы только одна клавиша
                bindings.setdefault(key, []).append(p)
            config.save(cfg)
        elif choice == "2":
            if remove_phrase(bindings, config.norm(ask("Фраза: "))):
                config.save(cfg)
            else:
                print("Такой фразы нет")


def remove_phrase(bindings, phrase):
    found = False
    for key in list(bindings):
        if phrase in bindings[key]:
            bindings[key].remove(phrase)
            found = True
            if not bindings[key]:
                del bindings[key]
    return found


def main():
    cfg = config.load()
    while True:
        heroes = list(cfg["heroes"])
        print(f"\nАктивный профиль: {cfg['active']}")
        print("Герои:", ", ".join(heroes) or "нет")
        choice = ask("1 общие клавиши, 2 герой (изменить/создать), 3 удалить героя, "
                     "4 выбрать активного, 5 задержка, 0 выход: ")
        if choice == "0":
            return
        if choice == "1":
            edit_bindings("Общие", cfg["default"], cfg)
        elif choice == "2":
            name = ask("Имя героя: ")
            if not name or name == "default":
                continue
            if name not in cfg["heroes"]:
                names = ask_list("Как называть его голосом (через запятую): ")
                cfg["heroes"][name] = {"names": names or [name], "bindings": {}}
                config.save(cfg)
            edit_bindings(name, cfg["heroes"][name]["bindings"], cfg)
        elif choice == "3":
            name = ask("Имя героя: ")
            if cfg["heroes"].pop(name, None):
                if cfg["active"] == name:
                    cfg["active"] = "default"
                config.save(cfg)
        elif choice == "4":
            name = ask("Имя героя или default: ")
            if name == "default" or name in cfg["heroes"]:
                cfg["active"] = name
                config.save(cfg)
            else:
                print("Нет такого героя")
        elif choice == "5":
            try:
                cfg["cast_delay"] = max(0.0, float(ask("Секунды: ").replace(",", ".")))
                config.save(cfg)
            except ValueError:
                print("Нужно число")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
