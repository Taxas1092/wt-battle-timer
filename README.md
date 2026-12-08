# WT Battle Timer

Русский | [English](#english)

Лёгкий Windows-таймер для учёта времени в боях War Thunder. Программа читает локальный HTTP API игры на `localhost:8111` и считает время только при активном бою.

![Интерфейс WT Battle Timer](docs/interface-preview.svg)

## Возможности

- Пять независимых профилей с фиксированным порядком и пользовательскими именами.
- Отдельные счётчики **общего времени** и **времени сегодня** для каждого профиля.
- Переименование профиля двойным кликом по его имени.
- Пауза и две отдельные кнопки сброса: **«Сброс общего»** обнуляет только бессрочный счётчик активного профиля, а **«Сброс сегодня»** — только счётчик «Сегодня».
- Проверка боя через `mission.json` и `map_info.json`, чтобы не считать время в ангаре.
- Тёмная компактная тема, трей-меню и автозагрузка Windows.
- Сохранение локальных данных рядом с EXE.

## Сборка

Нужен Python 3.10 или новее. Запустите `build.bat`: скрипт автоматически создаст виртуальное окружение, установит зависимости и соберёт `WT Battle Timer.exe`.

PyInstaller сначала создаёт файл `dist\WT Battle Timer.exe`, после чего `build.bat` копирует его в корень проекта как `WT Battle Timer.exe`. Запускайте именно корневой `WT Battle Timer.exe` или `run.bat`, который открывает этот же файл.

## Данные

Профили сохраняются локально в `wt_timer_data.json` рядом с EXE. Этот файл намеренно исключён из Git, чтобы личные данные и игровая статистика не публиковались.

---

<a id="english"></a>

## English

WT Battle Timer is a lightweight Windows timer that tracks time spent in War Thunder battles. It reads the game's local HTTP API at `localhost:8111` and only counts while a battle is active.

## Features

- Five independent profiles in a fixed order with custom names.
- Separate **total** and **today** timers for every profile.
- Rename a profile by double-clicking its name.
- Pause control and two explicit reset buttons: **Reset total** clears only the active profile's lifetime counter, while **Reset today** clears only its today counter.
- Battle detection via `mission.json` and `map_info.json`, preventing time from being counted in the hangar.
- Compact dark UI, system-tray menu, and Windows autostart.
- Local data stored next to the executable.

## Build

Python 3.10+ is required. Run `build.bat`; it creates a virtual environment, installs dependencies automatically, and builds `WT Battle Timer.exe`.

PyInstaller first produces `dist\WT Battle Timer.exe`; `build.bat` then copies the final executable to the project root as `WT Battle Timer.exe`. Run the root-level `WT Battle Timer.exe` or `run.bat`, which launches that same file.

## Data

Profile data is stored locally in `wt_timer_data.json` next to the EXE. The file is intentionally ignored by Git so personal usage data is never published.
