# Dell CLI

Распакуй архив CLI целиком в постоянный каталог. Python и Node.js уже в архиве, а операции KR используют отдельно установленные KR DevToolkit и KR QTS. Рядом с `DellTools.cmd` лежат `AGENTS.md` и [справочник CLI](CLI-REFERENCE.md).

Локальная поставка соответствует маркировке `0.1.4` в метаданных сборки из приложенного патча. `DellTools.cmd` не поддерживает `--version`, а номер нативной программы KR не является версией Dell CLI. Статус последнего внешнего релиза не подтверждён.

## Установка в PATH

В PowerShell из распакованного каталога запусти:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Install-DellTools.ps1
```

Установщик добавляет каталог в пользовательский `PATH` без администратора, не копирует файлы и не меняет системный `PATH`. Для предпросмотра допиши `-WhatIf`. Открой новый терминал и перезапусти процесс агента, чтобы они унаследовали обновлённый `PATH`. Проверь выбранный launcher через `where.exe DellTools.cmd`. Запускай команды из каталога проекта, а не из portable-папки. Сам launcher не меняет рабочий каталог, но отдельный бэкенд может разрешать пути по своим правилам.

Если устанавливать CLI в `PATH` не нужно, вызови его абсолютным путём из рабочей папки проекта: `& 'D:\Tools\KR-Dell-CLI\DellTools.cmd' -h` в PowerShell или `"D:\Tools\KR-Dell-CLI\DellTools.cmd" -h` в `cmd.exe`. Внутри другого `.cmd` используй `call`.

## Быстрый старт и помощь

```powershell
DellTools.cmd -h
DellTools.cmd list --json
DellTools.cmd describe validate --json
DellTools.cmd doctor
DellTools.cmd validate --help
DellTools.cmd knowledge search --help
```

На верхнем уровне `-h`, `--help` и `-help` равнозначны: справка показывает каталог команд, первые шаги и способ открыть встроенную памятку через `knowledge show`. Для автоматизации используй `list --json`, а затем `describe <команда> --json`. `describe` показывает маршрут и проверяет наличие компонентов по умолчанию без запуска бэкенда. Даже если `availability.available` равно `false`, описание известной команды возвращается с кодом `0`. Смотри `availability.missing` и `configuration`, а не только код возврата. Формат описания приведён в [справочнике CLI](CLI-REFERENCE.md#служебные-команды).

Для аргументов начинай с `DellTools.cmd <команда> --help`. Для подкоманды указывай её явно, например `knowledge search --help`. Командная справка может вызвать бэкенд или показать локальную подсказку Dell. Не переноси глобальный алиас `-help` на все бэкенды: для QTS он имеет свой синтаксис, например `qts -help pack`. Не вызывай `qts` без аргументов, чтобы посмотреть справку.

## Команды

| Задача | Команда |
|---|---|
| Проверка Enforce и конфигов | `validate`, с повторяемым `--external-scripts` при необходимости |
| Поиск класса, метода или поля | `vanilla PlayerBase` или `vanilla PlayerBase.OnDisconnect` |
| Сборка и распаковка PBO | `kr-build`, `kr-unpack` |
| Конвертация и подпись через KR | `kr-model`, `kr-texture`, `kr-debinarize`, `kr-imageset`, `kr-texture-edit`, `kr-animation`, `kr-sound`, `kr-sign` |
| Проверка двух сборок и лога | `pbo-diff`, `log-check` |
| Инспекция и сравнение MLOD | `p3d-info`, `p3d-validate`, `p3d-diff`, `p3d-preflight` |
| Анимации RTM и SEAnim | `animation` |
| Анализ .layout, идентификаторы и HTML-превью | `layout-check`, `layout-ids`, `layout-preview` |
| Сравнение NavMesh TESM 6 / DNAV 11 | `navmesh` |
| Пресеты и жизненный цикл DayZ | `qts -help pack`, `qts status`, затем запуск нужного тестового пресета |
| Статус игрового MCP и подключение к нему | `runtime-status`, `runtime-stdio` |
| GLB, материалы и HTML-превью P3D | `p3d-to-glb`, `rvmat-inspect`, `p3d-html` |
| Сценарии и сравнение UI-отчётов | `layout-scenario`, `layout-diff` |
| Строгий аудит ODOL | `odol-inspect` с локальным `--backend-root`, `odol-diff` |
| Ретопология и контроль геометрии | `remesh` с Blender и настроенным backend, `remesh-gate` для проверки |
| Автоматизация Terrain Builder | `terrain-builder`, требуется установленный Terrain Builder и явно выбранный экземпляр |
| Подготовка локальной базы знаний | `knowledge-chunk` создаёт JSONL и SQL рядом с входным Markdown |
| Поиск в DayZ Knowledge Pack | `knowledge search` находит документы, `knowledge show` читает нужные строки |

Используй [справочник CLI](CLI-REFERENCE.md) для полного каталога и снимков справки. Наличие маршрута не гарантирует, что бэкенд сработает. При обычном вызове KR и QTS получают свои аргументы и возвращают свои коды.

## Проверка аддона

1. Сверь объявления через `vanilla 'PlayerBase.OnDisconnect' --root 'D:\Vanilla\scripts'`. Затем запусти `validate 'D:\Mods\MyAddon' --vanilla-root 'D:\Vanilla\scripts' --external-scripts 'D:\Mods\Dependency' --terse`. Повтори `--external-scripts` для нужных зависимостей. По возможности передай `--game-root` с установкой игры, чтобы сверить исходники vanilla с `dta\scripts.pbo` нужной сборки. `validate`: `0` = PASS, `1` = FAIL, `2` = WARN. Это не проверка компиляции игры.
2. Для отдельной сборки сначала проверь план: `kr-build 'D:\Mods\MyAddon' 'D:\Builds\new.pbo' --temp 'D:\Builds\scratch' --dry-run`. Project Builder может создать каталог temp даже в этом режиме, но не пишет PBO. Убери `--dry-run`, когда план и путь подтверждены. После записи сравни с эталоном: `pbo-diff --old 'D:\Builds\accepted.pbo' --new 'D:\Builds\new.pbo' --out 'D:\Builds\diff.json'`. Отчёт не должен существовать. Код `0` означает, что сравнение выполнено, а не что PBO одинаковы.
3. Для игрового прогона начни с `qts -help pack` и `qts status`. Выбери нужный тестовый пресет и явно задай режим упаковки: например, `qts launch -preset=dev +server +client -pack`, если комплект уже собран и подключён. Замени `dev` именем своего пресета. `+pack` пакует изменившиеся исходники пресета, `-pack` отключает упаковку. Если пакуешь через QTS, сравни эталон с PBO, полученным именно этой сборкой.
4. Возьми script log нужной стороны из фактического запуска и выполни `log-check 'D:\Test\script.log' --addon-root 'D:\Mods\MyAddon'`. Убедись, что файл относится к этому запуску и нужной сборке. Читай `evidence_current`, `compile_side`, `verdict` и `compile_claim_allowed`, а не только код возврата: `0` возможен даже без доказательства компиляции. Поведение в игре проверяй отдельно.

Для HTML-превью со сжатыми PAA подготовь копии модели и текстур в отдельной папке. Конвертируй только копии PAA, например `kr-texture '.\stage\model_co.paa' --texture-to png`, затем вызови `p3d-html '.\stage\model.p3d' --textures '.\stage' --output '.\preview'`.

Для проверки UI передавай один и тот же абсолютный путь к сценарию. `layout-diff` разрешает относительный `--scenario` от корня бэкенда, а не от рабочей папки проекта.

```powershell
$scenario = (Resolve-Path '.\scenario.json').Path
DellTools.cmd layout-scenario --scenario "$scenario" --viewport 1280x720 --out '.\render.json' --report '.\render-report.json'
DellTools.cmd layout-diff --scenario "$scenario" --observed '.\render.json' --report '.\diff-report.json'
```

## Утилиты из существующих локальных проектов

| Команды | Что указать |
|---|---|
| `world-craft-build`, `map-convert` | `DELL_WORLD_CRAFT_BUILD` и `DELL_MAP_CONVERTER` с путями к готовым `world_craft_real.exe` и `dzconv.exe` |
| `asset-collision`, `asset-texture-check` | `DELL_ASSET_WORKBENCH_ROOT` с локальным Asset Workbench |
| `vehicle-proxy-audit`, `vehicle-proxy-preview` | `DELL_VEHICLE_PROXY_ROOT` с исходниками backend и `DELL_TOOLS_PYTHON` с окружением, где установлены его зависимости |
| `model-catalog`, `model-extract` | `DELL_MODEL_CATALOG_ROOT` с каталогом инструментов Model Catalog |
| `layout-framework` | `DELL_LAYOUT_STUDIO_ROOT` с исходниками LayoutStudio. Читает запрос `{"action":"import","source":"…","path":"menu.layout"}` из stdin. Для экспорта передай `{"action":"export","document":…}` |
| `layout-forge`, `pbo-catalog`, `semantic-index`, `cpg-bridge` | `DELL_AGENTIC_SCRIPTS` с подготовленным набором скриптов и его runtime-конфигурацией. Для `cpg-bridge` укажи Python с установленным enforce-cpg через `DELL_TOOLS_PYTHON` |
| `enforce-lsp` | `DELL_ENFORCE_LSP_EXE` с готовым language server; вызов по stdio |
| `testbench` | `DELL_TESTBENCH_ROOT` с checkout DZ Testbench и настроенным DayZServer |
| `workshop` | `DELL_WORKSHOP_EXE` с готовым Dell Workshop Publisher |
| `observer-build`, `server-admin-headless` | `DELL_WORLD_OBSERVER_ROOT` или `DELL_SERVER_ADMIN_ROOT` с локальным checkout и нужной конфигурацией |

У локальных интеграций `list --json` указывает имя переменной, а `doctor` отдельно показывает наличие точки входа (`entry_found`) и нужного интерпретатора (`runner_found`). Это не проверка зависимостей или успешного запуска. Для другого Node задай `DELL_NODE_EXE`. Terrain Probe и Enforce Server Bridge работают внутри запущенной игры.

## Локальная настройка

- `DELL_KR_TOOLKIT_ROOT` — папка установки KR, если она отличается от стандартной.
- `DELL_KR_QTS_EXE` — путь к `qtsctl.exe`. Можно указать `KR_QTS.exe`, если `qtsctl.exe` лежит рядом с ним. Без переменной CLI ищет `qtsctl.exe` в `PATH`, затем в каталоге `KR_QTS`, соседнем с папкой portable CLI.
- `DAYZ_VANILLA_ROOT` — папка извлечённых vanilla scripts. Для `vanilla` можно вместо неё явно передать `--yadz-root` либо задать `YADZ_DIFF_HOME` с локальным `dist/api.json`. Если задан `YADZ_DIFF_HOME`, используй `--root`, чтобы искать по скриптам. Для `validate` нужен именно каталог скриптов, не индекс YADZ.
- `DELL_RUNTIME_PROFILE` — файл stdio-профиля. Вместо переменной можно передать `--profile <файл>`. Формат — JSON с `command` и массивом `args`. Канал подключается к твоему runtime Workbench, который должен быть настроен отдельно.
- `DELL_DAYZ_TOOLS_ROOT` — путь к checkout при запуске CLI из исходников, либо для подмены встроенных backend-скриптов.
- `DAYZ_KNOWLEDGE_PACK_HOME` — локальная папка Knowledge Pack. Альтернатива — один раз указать её через `knowledge configure <папка>`.

Встроенный раздел `dell` работает без внешней настройки. Внешний Knowledge Pack можно подключить отдельно:

```powershell
DellTools.cmd knowledge search 'compile_claim_allowed' --section dell
DellTools.cmd knowledge show 'dell/agent-workflows.md' --line 1 --lines 30
DellTools.cmd knowledge configure 'D:\Docs\DayZ-Modding-Knowledge-Pack'
DellTools.cmd knowledge search 'navmesh TESM' --limit 4
DellTools.cmd knowledge show 'knowledge/dayz-navmesh-format.md' --line 1 --lines 30
```

По умолчанию поиск охватывает `dell` и разделы `knowledge/`, `decisions/`, `examples/`, `sources/` настроенного внешнего пакета. Если пакет не настроен, ищет только в `dell`. В `show` передавай `relative_path` и `line` из выдачи. Внешняя папка не изменяется.

Пример профиля Workbench в WSL:

```json
{
  "command": "wsl.exe",
  "args": ["--distribution", "Fedora", "--exec",
    "/home/dell/DayZ-Asset-Workbench/runtime/asset-tools/venv/bin/python",
    "/home/dell/DayZ-Asset-Workbench/integrations/dayz-mcp/linux_host.py"]
}
```

`runtime-status --profile <путь>` сообщает результат инициализации, список инструментов и `bridge_status`. Успешный вызов `bridge_status` не подтверждает подключение игры. Проверь в результате, что нужные peers сервера и клиента подключены и свежи. Для MCP-клиента используй `command` и `args` из своего профиля либо bundled `python.exe` с аргументами `dell\dell_cli.py runtime-stdio --profile <путь>`. Оба runtime-вызова запускают процесс из каталога профиля.

## Исходники и сборка

Следующие команды предназначены для исходного checkout, а не распакованного архива. Список операций доступен без бэкендов: `python .\cli\dell_cli.py list --json`. Для запуска бэкендов из исходников задай `DELL_DAYZ_TOOLS_ROOT` с путём к совместимому локальному checkout `dayz-tools`.

Для сборки portable нужен доступ к `dayz-tools` с CLI-адаптером, который предоставляет `toolkit.py actions` и `toolkit.py run <action> ...`, и с модулями из `installer/build.py`. Публичная ветка не содержит исходники этой зависимости и её патчи. Обычный checkout без адаптера не подходит: проверь команды адаптера перед сборкой. `doctor` и `describe` проверяют наличие файлов, но не совместимость интерфейса.

Проверенные рантаймы: [Python 3.14.11](https://www.python.org/downloads/release/python-31411/) и [Node.js 24.24.0 LTS](https://nodejs.org/dist/v24.24.0/), Windows x64. В этой обновлённой копии launcher предпочитает `dell\python314\python.exe`; свежая сборка с одним интерпретатором использует `dell\python\python.exe`. Версию Node показывает `dell\node\node.exe --version`.

В portable-поставке используй `DellTools.cmd list` и `doctor`. Внутренние `toolkit.py list/find/verify/prepare` требуют полный checkout `dayz-tools` с каталогом; `toolkit.py actions` и `doctor` работают без него.

```powershell
python .\installer\build.py `
  --cli-only `
  --build-dir D:\Builds\kr-dell `
  --dayz-tools D:\Projects\dayz-tools `
  --python-zip D:\Downloads\python-3.14.11-embed-amd64.zip `
  --node-zip D:\Downloads\node-v24.24.0-win-x64.zip `
  --output D:\Builds\release
```

Для сборки установщика штатного окна KR с комплектом CLI убери `--cli-only` и добавь `--iscc <путь к ISCC.exe>`. В форке окно KR сохраняет штатные настройки и запуск установленных продуктов KR.
