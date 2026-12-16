"""Чтение, проверка и сохранение config.json."""
import json
import os
import re
from pathlib import Path

PATH = Path(__file__).with_name("config.json")
HERO_WORD = "герой"
SKILL_WORDS = {"спел", "спелл", "скил", "скилл", "ульт", "ульта"}
DELAYS = {"combo_gap": 0.2, "cast_gap": 0.2, "cast_delay": 0.6}
# Кроме одиночных символов разрешены эти названия клавиш
SPECIAL_KEYS = {"space", "tab", "enter", "esc", "shift", "ctrl", "alt", "rclick",
                *(f"f{i}" for i in range(1, 13))}


def valid_key(key):
    return key in SPECIAL_KEYS or (len(key) == 1 and not key.isspace())


PAUSE = re.compile(r"(\d+(?:\.\d+)?)s")  # "0.5s" = пауза полсекунды


def valid_action(action):
    """Одна клавиша ("q") или комбо ("w w q r 0.5s f")."""
    steps = action.split()
    return bool(steps) and all(valid_key(s) or PAUSE.fullmatch(s) for s in steps)


def clean_action(text):
    return " ".join(text.lower().replace(",", ".").split())


def remove_action(bindings, action):
    bindings.pop(action, None)


def set_binding(bindings, phrases, action, old_action=None):
    """Добавляет или заменяет строку. У фразы всегда только одно действие."""
    action = clean_action(action)
    phrases = list(dict.fromkeys(norm(p) for p in phrases if p.strip()))
    if not phrases:
        raise ValueError("Введите хотя бы одну фразу")
    if not valid_action(action):
        raise ValueError(f"Непонятные клавиши: {action}")
    if old_action:
        remove_action(bindings, old_action)
    for key in list(bindings):
        bindings[key] = [p for p in bindings[key] if norm(p) not in phrases]
        if not bindings[key]:
            del bindings[key]
    bindings.setdefault(action, []).extend(phrases)


def norm(phrase):
    return " ".join(phrase.lower().split())


def load():
    try:
        cfg = json.loads(PATH.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"Ошибка в config.json, строка {e.lineno}: {e.msg}")
    if "cast_gap" not in cfg:  # конфиг старой версии
        upgrade(cfg)
        save(cfg)
    if cfg.get("version", 0) < 3:
        add_aliases(cfg)
        cfg["version"] = 3
        save(cfg)
    for bindings in [cfg["default"], *(h["bindings"] for h in cfg["heroes"].values())]:
        for key in bindings:
            if not valid_action(key):
                raise SystemExit(f"config.json: непонятное действие '{key}'")
    return cfg


def upgrade(cfg):
    """Обновляет старый config.json, не трогая ваши привязки."""
    cfg["combo_gap"] = DELAYS["combo_gap"]
    cfg["cast_gap"] = DELAYS["cast_gap"]
    for hero in cfg["heroes"].values():
        hero["bindings"] = {a.replace(" r 0.5s ", " r "): p for a, p in hero["bindings"].items()}
    invoker = cfg["heroes"].get("invoker", {}).get("bindings", {})
    for phrases in invoker.values():
        if "удар солнца" in phrases:
            phrases += [p for p in ("сан страйк", "солнечный удар") if p not in phrases]


def add_aliases(cfg):
    """Простые слова вместо "снэп" и "санстрайк", которых модель не знает."""
    invoker = cfg["heroes"].get("invoker", {}).get("bindings", {})
    used = {p for ps in [*invoker.values(), *cfg["default"].values()] for p in ps}
    for action, word in (("q q q r f", "мороз"), ("e e e r f", "солнце")):
        if action in invoker and word not in used:
            invoker[action].append(word)


def shared(cfg, hero):
    """Общие привязки для героя. Без "skills" бинды на скиллы не берутся."""
    skills = cfg["heroes"].get(hero, {}).get("skills", True)
    rows = {a: [p for p in ps if skills or not SKILL_WORDS & set(norm(p).split())]
            for a, ps in cfg["default"].items()}
    return {a: ps for a, ps in rows.items() if ps}


def inherited(cfg, hero):
    """Общие привязки, которые действуют для героя: действие -> фразы."""
    own = {norm(p) for ps in cfg["heroes"][hero]["bindings"].values() for p in ps}
    rows = {a: [p for p in ps if norm(p) not in own] for a, ps in shared(cfg, hero).items()}
    return {a: ps for a, ps in rows.items() if ps}


def save(cfg):
    tmp = PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, PATH)


def commands_for(cfg, hero):
    """Фраза -> действие. Привязки героя заменяют общие с той же фразой."""
    commands = {}
    layers = [shared(cfg, hero)]
    if hero in cfg["heroes"]:
        layers.append(cfg["heroes"][hero]["bindings"])
    for bindings in layers:
        for key, phrases in bindings.items():
            for p in phrases:
                commands[norm(p)] = key
    # Переключение героя голосом: "герой пудж", "герой общий"
    for name, data in cfg["heroes"].items():
        for spoken in data["names"]:
            commands[f"{HERO_WORD} {norm(spoken)}"] = f"hero:{name}"
    commands[f"{HERO_WORD} общий"] = "hero:default"
    return commands