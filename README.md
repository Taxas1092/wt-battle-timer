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
- Шестерёнка настроек: автозагрузка, сброс «Сегодня» при запуске и периодический автосброс с настраиваемым интервалом (по умолчанию — 24 часа).
- При автозапуске программа сразу скрыта в системном трее; окно открывается только через «Показать» в меню иконки.
- Сохранение локальных данных в AppData, отдельно от EXE.

## Быстрый запуск — готовый EXE

Самый простой вариант — скачать готовый `WT-Battle-Timer.exe` из раздела [Releases](../../releases/latest), распаковать его в любую папку и дважды кликнуть по EXE. Python, `pip` и сборка для этого варианта **не нужны**. Профили и статистика автоматически сохраняются в `%APPDATA%\\WT Battle Timer\\wt_timer_data.json`.

## Сборка из исходников

Если нужен самостоятельный билд, запустите `build.bat`. Скрипт сначала ищет Python 3.10+ через Windows Python Launcher (`py`), поэтому старая команда `python` в PATH не мешает. Если подходящей версии нет, `build.bat` автоматически устанавливает Python 3.12 через Windows Package Manager (`winget`), затем создаёт виртуальное окружение, устанавливает зависимости и собирает `WT Battle Timer.exe`.

PyInstaller сначала создаёт файл `dist\WT Battle Timer.exe`, после чего `build.bat` копирует его в корень проекта как `WT Battle Timer.exe`. Запускайте именно корневой `WT Battle Timer.exe` или `run.bat`, который открывает этот же файл.

## Запуск в Windows — пошагово

Готовый EXE намеренно не хранится в репозитории. Чтобы получить его из исходников:

1. **Рекомендуется:** откройте [Releases](../../releases/latest), скачайте `WT-Battle-Timer.exe` из блока **Assets**, поместите его в отдельную папку и запустите двойным кликом. Python не требуется.
2. **Для сборки из исходников:** скачайте проект через **Code → Download ZIP**, распакуйте его и дважды кликните `build.bat`.
3. Скрипт сам выберет Python 3.10+ или установит Python 3.12 через `winget`. Для автоматической установки нужен современный Windows 10/11 с компонентом «Установщик приложений»; если его нет, скрипт откроет официальную страницу Python.
4. Дождитесь сообщения `Build completed successfully`. Ручной `pip install` не требуется.
5. В папке проекта появится `WT Battle Timer.exe`. В дальнейшем запускайте именно его или `run.bat`. Не запускайте файл из папки `dist`: он является промежуточным результатом сборки.

Файл `%APPDATA%\\WT Battle Timer\\wt_timer_data.json` хранит профили и счётчики. Не удаляйте его, если хотите сохранить статистику. При первом запуске новой версии прежний `wt_timer_data.json`, находящийся рядом с EXE, автоматически переносится в AppData; исходный файл остаётся как резервная копия.

В шестерёнке можно включить автосброс «Сегодня» и задать период от 1 до 8760 часов; новый по умолчанию равен 24 часам. Такой сброс одновременно очищает только значения «Сегодня» у всех пяти профилей и никогда не затрагивает «Общее время». Отдельная опция «Сбрасывать „Сегодня“ при запуске» делает то же самое при каждом новом запуске программы. Обе опции можно отключить.

## Данные

Профили сохраняются локально в `%APPDATA%\\WT Battle Timer\\wt_timer_data.json`. Этот файл намеренно не входит в Git, чтобы личные данные и игровая статистика не публиковались.

Исходный код, документация, иконка, сценарии сборки и `PROJECT_LOG.md` находятся в GitHub и могут быть восстановлены после удаления локальной папки проекта. В репозиторий намеренно не загружаются личная статистика из AppData, виртуальная среда и временные файлы сборки; готовый EXE всегда доступен в [Releases](../../releases/latest).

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
- A settings gear for autostart, resetting Today on every app launch, and scheduled Today resets with a configurable interval (24 hours by default).
- On Windows autostart, the app begins hidden in the system tray; use “Show” from the tray menu to open its window.
- Local data stored in AppData, separately from the executable.

## Quick start — ready-made EXE

The easiest option is to download the ready-made `WT-Battle-Timer.exe` from [Releases](../../releases/latest), place it in any folder, and double-click it. **No Python, pip, or build step is required.** Profiles and statistics are saved automatically in `%APPDATA%\\WT Battle Timer\\wt_timer_data.json`.

## Build from source

Run `build.bat` to build locally. It first looks for Python 3.10+ through the Windows Python Launcher (`py`), so an old `python` command in PATH does not interfere. If no supported version is found, it automatically installs Python 3.12 with Windows Package Manager (`winget`), then creates a virtual environment, installs dependencies, and builds `WT Battle Timer.exe`.

PyInstaller first produces `dist\WT Battle Timer.exe`; `build.bat` then copies the final executable to the project root as `WT Battle Timer.exe`. Run the root-level `WT Battle Timer.exe` or `run.bat`, which launches that same file.

## Running on Windows — step by step

The compiled EXE is intentionally not stored in the repository. To create it from source:

1. **Recommended:** open [Releases](../../releases/latest), download `WT-Battle-Timer.exe` under **Assets**, put it in its own folder, and double-click it. Python is not required.
2. **To build from source:** download the project through **Code → Download ZIP**, extract it, and double-click `build.bat`.
3. The script chooses Python 3.10+ automatically or installs Python 3.12 through `winget`. Automatic installation requires current Windows 10/11 with App Installer; otherwise the script opens the official Python download page.
4. Wait for `Build completed successfully`. No manual `pip install` is needed.
5. `WT Battle Timer.exe` will appear in the project root. Use that file or `run.bat` later. Do not launch the file from `dist`; it is an intermediate build output.

`%APPDATA%\\WT Battle Timer\\wt_timer_data.json` stores profiles and timer values. Keep it if you want to retain your statistics. On the first run, the new version migrates a legacy `wt_timer_data.json` found next to the EXE and leaves that old file as a backup.

Use the settings gear to enable scheduled Today resets and choose an interval from 1 to 8760 hours; the default is 24 hours. A scheduled reset clears only the Today values for all five profiles and never changes lifetime totals. The separate “Reset Today on launch” option performs the same Today-only reset every time the app starts. Both options can be disabled.

## Data

Profile data is stored locally in `%APPDATA%\\WT Battle Timer\\wt_timer_data.json`. The file is intentionally ignored by Git so personal usage data is never published.

Source code, documentation, the icon, build scripts, and `PROJECT_LOG.md` are stored on GitHub and can be restored after deleting the local project folder. Personal AppData statistics, the virtual environment, and temporary build output are intentionally excluded; the ready-made EXE is always available from [Releases](../../releases/latest).
