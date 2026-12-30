# Справочник Dell CLI 0.1.4

**56 операций в `list --json`** плюс служебные `list`, `doctor` и `describe`. Не все операции доступны без подключения внешних программ. Таблицы опускают общий префикс `DellTools.cmd`, а блоки ниже показывают снимки справки команд и подкоманд. `0.1.4` обозначает локальную сборку по метаданным приложенного патча, а не последний подтверждённый внешний релиз. У самого `DellTools.cmd` нет ключа `--version`.

## Запуск и обнаружение

Открой терминал в каталоге проекта. После [установки в пользовательский PATH](Dell.md#установка-в-path) перезапусти терминал и процесс агента, затем вызывай `DellTools.cmd` по имени. Если CLI не в `PATH`, используй абсолютный путь, например `& 'D:\Tools\KR-Dell-CLI\DellTools.cmd' --help` в PowerShell. В `cmd.exe` вызови `"D:\Tools\KR-Dell-CLI\DellTools.cmd" --help`, а из `.cmd`-сценария используй `call`.

~~~powershell
DellTools.cmd -h
DellTools.cmd list --json
DellTools.cmd describe validate --json
DellTools.cmd doctor
DellTools.cmd validate --help
DellTools.cmd knowledge search --help
~~~

Глобальные `-h`, `--help`, `-help` показывают одно текстовое руководство: быстрый старт, путь к встроенной памятке и каталог операций. Они не запускают бэкенды. Для агента это точка входа, а не формат данных: перечень операций получай через `list --json`, сведения об отдельной команде через `describe COMMAND --json`. За аргументами обращайся к `<команда> --help` или `<команда> <подкоманда> --help`, учитывая правила бэкенда. Обычный `doctor` выводит JSON с локальными путями и настройками, поэтому не прикладывай его необработанный вывод к внешним отчётам.

В синтаксисе [...] означает необязательный аргумент, / разделяет варианты вызова, ... означает повторение. Заменяй прописные имена путями или значениями. Пути с пробелами заключай в кавычки.

Внешний бэкенд настраивается переменной в последней колонке. `doctor` проверяет доступность точки входа, но не подтвердит, что её зависимости установлены или что она запускается. Нативные аргументы зависят от установленной версии бэкенда.

## Служебные команды

| Инструмент | Синтаксис | Назначение | Настройка |
|---|---|---|---|
| `list` | `list [--json]` | Список операций. | — |
| `doctor` | `doctor` | Доступность локальных программ и настроек. | — |
| `describe` | `describe COMMAND --json` | Машинное описание одной команды без запуска бэкенда. | — |

`describe COMMAND --json` принимает имена из `list --json` и служебные `list`, `doctor`, `describe`. Для известной команды код `0` означает, что JSON-описание сформировано, в том числе при `availability.available: false`. Неизвестная команда или неправильный синтаксис, включая отсутствие `--json`, возвращает `2`. `describe --help` выводит текстовую справку.

| Поле JSON (`schema_version: 1`) | Как читать |
|---|---|
| `command`, `description` | Имя операции и краткое описание. |
| `route` | `kind`, `entry`, `runner`, `arguments`: категория маршрута, имя или относительная точка входа (либо `null`), тип запуска и аргументы, которые добавляет обёртка. Это не разрешённый абсолютный путь и не полный список допустимых аргументов. |
| `availability` | `available` и `missing` относятся только к маршруту по умолчанию в текущем окружении. Точка входа или интерпретатор могут быть найдены, даже если запуск бэкенда не сработает. Явные параметры будущего вызова, например `vanilla --root` или `runtime-status --profile`, могут изменить результат. |
| `configuration` | Массив записей `target`, `environment`, `options`, `required`, `fallbacks`. Они описывают переменные, параметры и запасные варианты, а не фактические значения локальных настроек. |
| `report` | Необязательное поле для `validate`, `pbo-diff` и `log-check`: куда пишется отчёт, какие поля и коды возврата читать и что результат может доказать. Это метаданные, а не результат исполнения команды. |

Пример разбора без запуска анализатора: `$info = DellTools.cmd describe validate --json | ConvertFrom-Json`. Проверь `$LASTEXITCODE`, затем `$info.availability.missing` и `$info.report`. Для проверки фактических путей используй `doctor`, для параметров операции используй её справку.

## Моды, PBO и диагностика

| Инструмент | Синтаксис | Назначение | Настройка |
|---|---|---|---|
| `validate` | `validate ADDON [--terse] [--vanilla-root DIR] [--external-scripts DIR] [--game-root DIR]` | Статический анализ исходников аддона. | — |
| `pbo-diff` | `pbo-diff --old BASELINE.pbo --new BUILD.pbo --out NEW.json [--ignore-prefix PREFIX]` | Сравнить два несжатых PBO. `NEW.json` не должен существовать. | — |
| `log-check` | `log-check LOG --addon-root DIR [--dependency-catalog FILE.json]` | Проверить журнал, принадлежность ошибок и свежесть. | — |
| `pbo-catalog` | `pbo-catalog status / refresh [--full-headers] / resolve ADDON... [--index]` | Использовать существующий индекс PBO и addon-зависимостей. | `DELL_AGENTIC_SCRIPTS` |

**Как читать результаты:**

- `validate`: `0` = PASS, `1` = FAIL, `2` = WARN. Передай корень vanilla-скриптов для правил, зависящих от vanilla, и повтори `--external-scripts` для корней зависимостей. С `--game-root` проверяется соответствие дерева установленной сборке игры. PASS означает только отсутствие находок статического анализатора.
- `pbo-diff`: код `0` означает успешное сравнение, а не идентичность. Проверь добавленные, удалённые и изменённые записи и свойства заголовка. Повторяемый `--ignore-prefix` исключает изменения только из `differing_not_ignored`, а не из полного списка `differing`.
- `log-check`: для разобранного отчёта код `1` означает `fail_current_addon`, `2` означает `dependency_issue_read_only`, `0` возможен и для предупреждений или устаревшего лога. Проверка CLI по умолчанию отбрасывает логи старше 24 часов, но не сопоставляет их с началом конкретного прогона или предыдущим снимком. Возьми лог фактического запуска и проверь `evidence_current`, `compile_side`, `verdict` и `compile_claim_allowed`. Даже успешный отчёт не доказывает, что игровое поведение проверено.

## Vanilla, база знаний, агенты и игра

| Инструмент | Синтаксис | Назначение | Настройка |
|---|---|---|---|
| `vanilla` | `vanilla QUERY [--root SCRIPTS_DIR] [--yadz-root YADZ_DIR]` | Найти класс или Class.Method. Выбирай один из двух корней. | — |
| `knowledge` | `knowledge [--root DIR] configure DIRECTORY / search QUERY [--section SECT] [--limit N] [--context N] / show PATH [--line N] [--lines N]` | Подключить Knowledge Pack, искать фрагменты и читать строки. | — |
| `knowledge-chunk` | `knowledge-chunk DOCUMENT.md` | Создать JSONL и SQL рядом с входным Markdown. | — |
| `runtime-status` | `runtime-status [--profile PROFILE.json]` | Получить инструменты и bridge_status существующего MCP. | — |
| `runtime-stdio` | `runtime-stdio [--profile PROFILE.json]` | Передать stdio существующему MCP-серверу из локального профиля. | — |
| `qts` | `qts help / launch / restart / stop / status / show / quit / -help TOPIC` | Управлять тестовыми пресетами KR QTS. | — |
| `semantic-index` | `semantic-index MOD_DIR [--query TEXT] [--impact SYMBOL] [--limit N] [--rebuild] [--strict-hash]` | Локальный индекс Enforce и связанных данных проекта. | `DELL_AGENTIC_SCRIPTS` |
| `cpg-bridge` | `cpg-bridge ACTION [--addon-root DIR] [--config FILE] [--source NAME=PATH] [ARG ...]` | Запросы к Enforce CPG с настоящим порядком загрузки зависимостей. | `DELL_AGENTIC_SCRIPTS` |
| `enforce-lsp` | `enforce-lsp` | Подключить Enforce Language Server по stdio через LSP-клиент. | `DELL_ENFORCE_LSP_EXE` |
| `testbench` | `testbench -ServerDir DIR -Mods DZTestbench [-ServerExe EXE] [-Config FILE] [-Port N] [-ProfilesName NAME] [-TimeoutSec N]` | Запустить assertions на выбранном тестовом DayZServer. | `DELL_TESTBENCH_ROOT` |

## Модели, материалы и анимации

| Инструмент | Синтаксис | Назначение | Настройка |
|---|---|---|---|
| `p3d-info` | `p3d-info MODEL.p3d` | Показать структуру MLOD. | — |
| `p3d-validate` | `p3d-validate MODEL.p3d [--normals-budget N] [--normals-severity WARN]` | Проверить структуру MLOD. | — |
| `p3d-diff` | `p3d-diff OLD.p3d NEW.p3d` | Сравнить две MLOD. | — |
| `p3d-preflight` | `p3d-preflight MODEL.p3d --contract CONTRACT.json [--json REPORT.json]` | Проверить MLOD по контракту проекта. | — |
| `p3d-to-glb` | `p3d-to-glb MODEL.p3d [RESULT.glb] [--textures DIR] [--info] [-v]` | Экспорт геометрии MLOD в GLB/glTF. | — |
| `p3d-html` | `p3d-html MODEL.p3d [--textures DIR ...] [--rvmats DIR ...] [--output DIR] [--mode embedded]` | Создать HTML-превью. Сжатые PAA можно подготовить как PNG через kr-texture. | — |
| `rvmat-inspect` | `rvmat-inspect FILE.rvmat [MORE.rvmat ...]` | Показать стадии и ссылки материалов. | — |
| `animation` | `animation FILE.rtm [--output REPORT.json]` | Инспекция RTM или SEAnim. | — |
| `odol-inspect` | `odol-inspect MODEL.p3d [--backend-root DIR] [--backend-manifest FILE] [--json REPORT.json]` | Построить строгое описание ODOL с локальным ридером. | — |
| `odol-diff` | `odol-diff REFERENCE.json CANDIDATE.json [--json REPORT.json]` | Сравнить два отчёта ODOL. | — |
| `remesh` | `remesh --blender EXE --input FILE --out-dir DIR [--target-faces N] [--backend BACKEND]` | Запустить Blender и настроенный backend ретопологии. | — |
| `remesh-gate` | `remesh-gate --result REPORT.json [--max-tris N] [--max-p95 FLOAT] [--max-pieces N]` | Проверить лимиты геометрии по результату ремеша. | — |
| `asset-collision` | `asset-collision --blend FILE --out OUTPUT [--object NAME] [--lods FILE]` | Подготовить Geometry LOD через локальный Asset Workbench. | `DELL_ASSET_WORKBENCH_ROOT` |
| `asset-texture-check` | `asset-texture-check --config MOD.json [--root DIR]` | Проверить карты и ссылки материалов через Asset Workbench. | `DELL_ASSET_WORKBENCH_ROOT` |
| `vehicle-proxy-audit` | `vehicle-proxy-audit --manifest MANIFEST.json --out DIR` | Проверить прокси транспорта и зависимости. | `DELL_VEHICLE_PROXY_ROOT` |
| `vehicle-proxy-preview` | `vehicle-proxy-preview --manifest MANIFEST.json --out DIR` | Сгенерировать превью прокси по тому же манифесту. | `DELL_VEHICLE_PROXY_ROOT` |
| `model-catalog` | `model-catalog [OPTIONS]` | Построить каталог моделей. Нативные опции приведены ниже. | `DELL_MODEL_CATALOG_ROOT` |
| `model-extract` | `model-extract FILE.pbo OUT_DIR` | Извлечь только P3D из архива. | `DELL_MODEL_CATALOG_ROOT` |

## Карты и интерфейс

| Инструмент | Синтаксис | Назначение | Настройка |
|---|---|---|---|
| `navmesh` | `navmesh --old-nm OLD.nm --new-nm NEW.nm --out REPORT.json [--old-terrain OLD.npz] [--new-terrain NEW.npz] [--cell-m N] [--local-m N] [--routes FILE]` | Сравнить TESM 6 / DNAV 11. TESM 9 этим backend не читается. | — |
| `terrain-builder` | `terrain-builder [--tb-exe EXE] ACTION [OPTIONS]` | Автоматизация выбранного сеанса Terrain Builder. | — |
| `world-craft-build` | `world-craft-build SOURCE_OR_PROJECT OUTPUT MAPPING.dze [MOD_DIR ...] [--map-id ID]` | Headless-сборка World Craft. | `DELL_WORLD_CRAFT_BUILD` |
| `map-convert` | `map-convert [--world WRP_NAME] [--skip-sat] [--extra-models LIST.txt] OUT_DIR MOD_DIR [MORE_MOD_DIR ...]` | Конвертация карты через dzconv. | `DELL_MAP_CONVERTER` |
| `layout-preview` | `layout-preview FILE.layout [-o OUT.html] [--layout-root DIR]` | Получить автономное HTML-превью. | — |
| `layout-check` | `layout-check FILE.layout [MORE.layout ...] [--check] [-o OUT] [--out-dir DIR] [--layout-root DIR] [--source-root DIR]` | Разобрать макет в JSON или проверить без записи JSON с `--check`. | — |
| `layout-ids` | `layout-ids FILE.layout [--json]` | Извлечь идентификаторы виджетов. Вызов уже оборачивает derive. | — |
| `layout-scenario` | `layout-scenario --scenario SCENARIO.json --viewport WIDTHxHEIGHT --out RENDER.json [--state STATE] [--report REPORT.json]` | Записать офлайн-рендер и, при необходимости, отдельный отчёт. | — |
| `layout-diff` | `layout-diff --observed RENDER.json [--expected REFERENCE.json] [--scenario SCENARIO.json] --report DIFF.json` | Сравнить рендеры и проверить дефекты. Для рендера `layout-scenario` передай тот же сценарий явно по абсолютному пути. Относительный путь `--scenario` разрешается от корня бэкенда, не от рабочей папки. | — |
| `layout-framework` | `layout-framework с REQUEST.json в stdin` | Принять JSON import/export через stdin. | `DELL_LAYOUT_STUDIO_ROOT` |
| `layout-forge` | `layout-forge ACTION [OPTIONS]` | Вызвать локальный Dell Layout Forge. | `DELL_AGENTIC_SCRIPTS` |

## Консольные программы KR

| Инструмент | Синтаксис | Назначение | Настройка |
|---|---|---|---|
| `kr-build` | `kr-build SOURCE [TARGET] [--dry-run] [--json] [OPTIONS]` | Инкрементальная сборка через Project Builder. Без `TARGET` результат только в temp, без PBO. При `--dry-run` локальный Project Builder 0.1.8 может создать каталог temp, но не пишет PBO. | — |
| `kr-unpack` | `kr-unpack FILE.pbo [--layout prefix] [--dry-run] [--json]` | Распаковать PBO через KR. | — |
| `kr-model` | `kr-model FILE.p3d [--dry-run] [--json] [OPTIONS]` | Преобразовать ODOL → MLOD и восстановить model.cfg. | — |
| `kr-texture` | `kr-texture FILE [--texture-to png] [--image-to paa] [--dry-run] [--json]` | Конвертировать текстуры. | — |
| `kr-debinarize` | `kr-debinarize FILE.bin [--dry-run] [--json] [OPTIONS]` | Разбинаризовать конфиг или ресурс. | — |
| `kr-imageset` | `kr-imageset ACTION [OPTIONS]` | Текстурные атласы EDDS и .imageset. | — |
| `kr-texture-edit` | `kr-texture-edit ACTION [OPTIONS]` | Редактирование и обработка текстур. | — |
| `kr-animation` | `kr-animation FILE.anm [--dry-run] [--json] [OPTIONS]` | Преобразовать ANM ⇄ TXA. | — |
| `kr-sound` | `kr-sound ogg WAV [--out DIR] [--dry-run] / info FILE.ogg` | Конвертировать звук или прочитать заголовок. | — |
| `kr-sign` | `kr-sign ACTION [OPTIONS]` | Ключи и подпись PBO через Addon Signer. | — |

## Публикация и сервер

| Инструмент | Синтаксис | Назначение | Настройка |
|---|---|---|---|
| `workshop` | `workshop profiles [--json] / validate OPTIONS / publish OPTIONS / gui` | Использовать Dell Workshop Publisher. Публикация требует выбора цели. | `DELL_WORKSHOP_EXE` |
| `observer-build` | `observer-build [OUTPUT_DIR]` | Собрать PBO World Observer из локального checkout. | `DELL_WORLD_OBSERVER_ROOT` |
| `server-admin-headless` | `server-admin-headless [OPTIONS]` | Запустить настроенный headless-агент server-admin. | `DELL_SERVER_ADMIN_ROOT` |

## Подкоманды и протоколы

- **`knowledge`** — configure, search, show. Секции поиска: all, dell, knowledge, decisions, examples, sources.
- **`qts`** — launch, restart, stop, status, show, quit, help. Разделы -help: commands, basic, mods, pack, params, output, exit. qts -help -json даёт схему команд.
- **`terrain-builder`** — launch, windows, menu, command, dialog_file, dialog_button, wait_log, save_loop, close, probe.
- **`kr-imageset`** — edds, atlas, unpack, info, read, write, pixels, game-path, refs.
- **`kr-texture-edit`** — resize, smdi, invert-green, split, convert, serve. Режим serve принимает JSON-строки из stdin.
- **`kr-sign`** — key-info, create-key, scan, sign.
- **`kr-sound`** — ogg, info.
- **`layout-framework`** — В stdin принимаются {"action":"import","source":"...","path":"menu.layout"} и {"action":"export","document":{...}}. В PowerShell: `Get-Content request.json -Raw | DellTools.cmd layout-framework`.
- **`layout-forge`** — health, inspect, apply, preview, verify. Далее параметры локального Dell Layout Forge.
- **`pbo-catalog`** — status, refresh, resolve. refresh --full-headers читает заголовки целиком; resolve ADDON --index запрашивает индексирование исходных записей.
- **`cpg-bridge`** — configure, index, full-index, doctor, find-symbol, find-references, find-callers, resolve-method, get-inheritance, impact, overview, audit-overrides, resolve-config, audit-configs, mod-surface. Повторяй --source NAME=PATH в фактическом порядке загрузки.
- **`workshop`** — profiles, validate, publish, gui. Пример валидации: workshop validate --profile MyMod --content PATH --preview PREVIEW.png --published-id ID --title TITLE --visibility private.

## Встроенный Knowledge Dell и внешний Knowledge Pack

~~~powershell
DellTools.cmd knowledge search 'compile_claim_allowed' --section dell
DellTools.cmd knowledge show 'dell/agent-workflows.md' --line 1 --lines 30
DellTools.cmd knowledge configure 'D:\Docs\DayZ-Modding-Knowledge-Pack'
DellTools.cmd knowledge search 'navmesh TESM' --limit 4
DellTools.cmd knowledge show 'knowledge/dayz-navmesh-format.md' --line 1 --lines 25
~~~

`--section dell` ищет только по встроенному руководству и не зависит от внешней настройки. `all` включает настроенный локальный Knowledge Pack; без него доступен только встроенный раздел. Для разового выбора внешнего источника передай `knowledge --root DIR search QUERY`. Для `show` используй `relative_path` и `line` из результата поиска.

## Общие настройки

- DELL_DAYZ_TOOLS_ROOT — внешний checkout утилит вместо встроенного набора.
- `DELL_KR_TOOLKIT_ROOT` задаёт папку KR DevToolkit. `DELL_KR_QTS_EXE` задаёт путь к `qtsctl.exe` или к `KR_QTS.exe`, рядом с которым лежит `qtsctl.exe`. Без этой переменной QTS ищется как `qtsctl.exe` в `PATH`, затем в каталоге `KR_QTS`, соседнем с папкой portable CLI.
- DELL_TOOLS_PYTHON — Python для внешних скриптов с локальными зависимостями. DELL_NODE_EXE — замена встроенного Node.js.
- DAYZ_KNOWLEDGE_PACK_HOME — переопределение пути Knowledge Pack. DAYZ_VANILLA_ROOT и YADZ_DIFF_HOME задают локальные vanilla-данные.
- DELL_RUNTIME_PROFILE — JSON с command и args для собственного runtime MCP.

## Справка команд и подкоманд

Справку конкретной операции запрашивай как `DellTools.cmd COMMAND --help`, а при наличии подкоманды как `DellTools.cmd COMMAND SUBCOMMAND --help`. `--help` может вызвать бэкенд. Для встроенных команд справку формирует Dell, для делегируемых операций она может быть нативной или краткой подсказкой обёртки с переменной настройки. Пример без настроенного Asset Workbench: `asset-collision --help` печатает подсказку Dell, а не список опций `workbench.py`. Совпадение всех трёх глобальных алиасов не гарантируется для бэкендов. QTS предоставляет нативные разделы, например `qts -help pack`; не используй пустой `qts` как запрос справки.

Ниже сохранены снимки справки CLI и локально установленных бэкендов. Они не подтверждают версии или наличие программ в твоём окружении. Имена в строках `usage:` (в том числе имена скриптов) относятся к источнику справки, запускать примеры нужно через `DellTools.cmd`. Если вывод включает примеры запуска, это не означает, что их нужно выполнять для получения справки.

### `DellTools.cmd animation --help`

~~~text
usage: dayz-animation-formats inspect [-h] [--output OUTPUT] file

positional arguments:
  file

options:
  -h, --help       show this help message and exit
  --output OUTPUT
~~~

### `DellTools.cmd asset-collision --help`

~~~text
usage: workbench.py prepare-collision [-h] --blend BLEND [--object OBJECT]
                                      [--lods LODS] --out OUT
                                      [--out-blend OUT_BLEND]
                                      [--min-part MIN_PART] [--thin THIN]
                                      [--thicken THICKEN]
                                      [--min-span MIN_SPAN] [--inside X Y Z]
                                      [--split-loose] [--shell]

options:
  -h, --help            show this help message and exit
  --blend BLEND
  --object OBJECT       Source mesh (repeat); default: visual LOD 0 of --lods
                        or all meshes
  --lods LODS           Existing layout; its geometry is replaced, other roles
                        kept
  --out OUT             Layout JSON to write for build-static --lods
  --out-blend OUT_BLEND
                        Scene to save with the hulls (default: --blend in
                        place)
  --min-part MIN_PART   m; smaller parts get no collision
  --thin THIN           m; thinner parts are panels
  --thicken THICKEN     m; panel extrusion away from --inside
  --min-span MIN_SPAN   m; panels with a shorter side are skipped
  --inside X Y Z        Interior point (default: bounds centre)
  --split-loose         One hull per connected piece of a mesh
  --shell               Add floor, ceiling and wall slabs around the bounds
~~~

### `DellTools.cmd asset-texture-check --help`

~~~text
usage: workbench.py texture-check [-h] --config CONFIG [--root ROOT]

options:
  -h, --help       show this help message and exit
  --config CONFIG  mod.json of the mod project
  --root ROOT      Extra folder for references outside the mod prefixes (e.g.
                   the work drive); repeatable
~~~

### `DellTools.cmd cpg-bridge --help`

~~~text
cpg-bridge: Query a project-scoped Enforce graph through its CLI adapter
Configure DELL_AGENTIC_SCRIPTS for the local backend.
~~~

### `DellTools.cmd enforce-lsp --help`

~~~text
enforce-lsp: Run the installed Enforce language server over stdio
Configure DELL_ENFORCE_LSP_EXE for the local backend.
Start the LSP over stdio.
~~~

### `DellTools.cmd knowledge-chunk --help`

~~~text
knowledge-chunk <local-markdown.md>  # writes .jsonl and .sql next to the file
~~~

### `DellTools.cmd kr-animation --help`

~~~text
usage: AnmConverter [-h] [--version] [--delete-source] [--overwrite]
                    [--dry-run] [--json] [--jobs-file ФАЙЛ] [--wait]
                    [ПУТЬ ...]

[KR] ANM Converter: ANM ⇄ TXA — чистая конвертация.

positional arguments:
  ПУТЬ              файлы и папки (со вложенными)

options:
  -h, --help        show this help message and exit
  --version         show program's version number and exit
  --delete-source   удалить исходник насовсем, когда результат записан
  --overwrite       перезаписать готовые результаты (прежние — копией в
                    .kr_devtoolkit\backup)
  --dry-run         план без записи
  --json            события строками JSON в stdout
  --jobs-file ФАЙЛ  JSON-список исходников вместо путей (окно передаёт
                    отмеченное)
  --wait            не закрывать консоль, если были ошибки или предупреждения
                    (для меню проводника)

    AnmConverter.exe x.anm                                → x.txa рядом
    AnmConverter.exe x.txa                                → x.anm рядом
    AnmConverter.exe "P:\мод\anims"                       обе стороны за один прогон

Только сам файл: ничего не берётся из ASI, ikpose и других ANM.

События и custom properties идут штатными блоками TXA $events и $custProps
(формат Workbench / DayzAnimationTools). То, чего в формате TXA нет, а в ANM
есть и от чего зависит игра — версия, флаг региона каждой кости, её место в
исходном порядке (движок раздаёт трансформы по порядку записи), — едет в самом
TXA комментариями // kr: и возвращается при обратной конвертации. TXA без этих
комментариев пишется в ANM версии ANIMSET6 с флагом 0 и порядком узлов, как это
делает Workbench, и отчёт предупреждает об этом: флаг 0 у спины превращает
клип-дельту в абсолютный.
~~~

### `DellTools.cmd kr-build --help`

~~~text
usage: ProjectBuilder [-h] [--set ИМЯ] [--create-key ИМЯ ПАПКА] [--list]
                      [--temp TEMP] [--root ROOT] [-j JOBS]
                      [--p3d {ours,vanilla}] [--binarize-models {on,off}]
                      [--rapify {on,off}] [--ignore-errors {on,off}]
                      [--odol-version ODOL_VERSION] [--exclude МАСКА]
                      [--level КОД=УРОВЕНЬ] [--fix КОД=ЗНАЧЕНИЕ] [--full]
                      [--dry-run] [-v] [--version] [--json] [--jobs-file ФАЙЛ]
                      [--settings-file ФАЙЛ] [--check-settings JSON]
                      [--key-info ФАЙЛ] [--mark МОДЕЛЬ КОД]
                      [source] [target]

Инкрементальная сборка мода DayZ в PBO через temp

positional arguments:
  source                папка мода (с $PBOPREFIX$)
  target                файл .pbo или папка (тогда PBO ляжет в её Addons под
                        именем папки мода); без него — только temp

options:
  -h, --help            show this help message and exit
  --set ИМЯ             запаковать набор из окна [KR] Project Builder (рабочий
                        список «без набора» — «-»)
  --create-key ИМЯ ПАПКА
                        создать пару ключей подписи ИМЯ.biprivatekey и
                        ИМЯ.bikey в ПАПКЕ (ключ с тем же именем там уже есть —
                        отказ)
  --list                коды проверок и исправлений с текущими значениями и
                        наборы окна
  --temp TEMP           корень temp; сильнее настройки temp (по умолчанию
                        P:\temp)
  --root ROOT           корень игровых данных (по умолчанию P:\)
  -j JOBS, --jobs JOBS  процессов; сильнее настройки jobs (0 — по числу ядер)
  --p3d {ours,vanilla}  чем бинаризовать модели: наш бинаризатор или
                        binarize.exe
  --binarize-models {on,off}
                        MLOD → ODOL; off — модели и их model.cfg в PBO как
                        есть (сильнее настройки binarize_models)
  --rapify {on,off}     конфиги и материалы в двоичном виде; off — текстом, с
                        .h и .hpp (сильнее настройки rapify)
  --ignore-errors {on,off}
                        on — ошибки остаются в отчёте, но мод пакуется; стоп
                        только на ошибке config.cpp, как у Addon Builder
                        (сильнее настройки ignore_errors)
  --odol-version ODOL_VERSION
                        версия ODOL; сильнее настроек odol_version (по
                        умолчанию 56)
  --exclude МАСКА       ещё не класть в PBO (можно повторять)
  --level КОД=УРОВЕНЬ   уровень вида проблем или отдельной проверки: error |
                        warning | info | off (можно повторять; коды — --list)
  --fix КОД=ЗНАЧЕНИЕ    исправление: off | pbo | source или своё значение
                        (можно повторять)
  --full                пересобрать всё, не глядя на temp
  --dry-run             показать план, ничего не писать
  -v, --verbose         полные списки
  --version             show program's version number and exit
  --json                машинный вывод: строка JSON на событие в stdout, отчёт
                        — в stderr; строка «stop» в stdin или Ctrl+Break —
                        мягкая остановка
  --jobs-file ФАЙЛ      пакет модов за один запуск: JSON [{"source": …,
                        "target": …|null}, …]
  --settings-file ФАЙЛ  общие настройки из этого файла (по умолчанию
                        %USERPROFILE%\.kr_devtoolkit\project_builder.json)
  --check-settings JSON
                        проверить значения настроек (объект JSON), ничего не
                        собирая
  --key-info ФАЙЛ       ключ подписи читается? приватный?
  --mark МОДЕЛЬ КОД     пометить находку на модели селекцией error_NN (прежний
                        файл — в бэкап)

примеры:
  ProjectBuilder P:\мод D:\MODS\@мод\Addons\мод.pbo   собрать и запаковать
  ProjectBuilder P:\мод D:\MODS\@мод                  папка вместо .pbo: в её Addons,
                                                      имя PBO — как у папки мода
  ProjectBuilder P:\мод                               всё, кроме PBO: результат — в temp
  ProjectBuilder P:\мод out.pbo --dry-run             план без записи
  ProjectBuilder --set "Мебель"                       набор из окна [KR] Project Builder целиком
  ProjectBuilder --list                               коды проверок, исправлений и наборы
  ProjectBuilder --create-key KR D:\keys              пара ключей подписи KR.biprivatekey, KR.bikey
  ProjectBuilder --mark P:\мод\x.p3d geometry.quad_degenerate   пометить находку селекцией error_NN
  ProjectBuilder P:\мод out.pbo --level ref.missing=warning
  ProjectBuilder --jobs-file моды.json --json         пакет модов, события строками JSON

  --json — для программ, которые зовут ProjectBuilder: события (start, stage, finding,
  decision, refused, done, batch) по строке JSON в stdout, отчёт для человека — в
  stderr. Остановить мягко: строка «stop» в stdin или Ctrl+Break; PBO не пишется.
  Окно одних настроек: ProjectBuilder_GUI.exe --settings.

  Для окна (с --json): --list — каталог: defaults {values, files}, check {code,
  group, title, desc, default, locked, level}, fix {code, group, title, desc,
  options, default, locked, value}; --check-settings JSON — checked {ok, text};
  --key-info ФАЙЛ — key {name, private, error}; --create-key — created {prv, pub}
  или problem {text}; --mark МОДЕЛЬ КОД — marked {selection, lods, backup} или problem {text}.

  --level и --fix действуют только на этот запуск. Постоянные настройки — окно
  «Настройки» или %USERPROFILE%\.kr_devtoolkit\project_builder.json; на один мод —
  .kr_build.json в его корне. Код находки печатается в скобках после неё.

код выхода: 0 — собрано, 1 — есть ошибки (PBO не записан) или отказ.
лог: <temp>\<префикс>.kr_build.log (по умолчанию P:\temp\...).
~~~

### `DellTools.cmd kr-debinarize --help`

~~~text
usage: DeBinarizer [-h] [--version] [--delete-source] [--overwrite]
                   [--dry-run] [--json] [--jobs-file ФАЙЛ] [--wait]
                   [ПУТЬ ...]

[KR] DeBinarizer: бинарные (рапифицированные) файлы → текст.

positional arguments:
  ПУТЬ              файлы и папки (со вложенными)

options:
  -h, --help        show this help message and exit
  --version         show program's version number and exit
  --delete-source   удалить исходник насовсем, когда результат записан
  --overwrite       перезаписать готовые результаты (прежние — копией в
                    .kr_devtoolkit\backup)
  --dry-run         план без записи
  --json            события строками JSON в stdout
  --jobs-file ФАЙЛ  JSON-список исходников вместо путей (окно передаёт
                    отмеченное)
  --wait            не закрывать консоль, если были ошибки или предупреждения
                    (для меню проводника)

    DeBinarizer.exe config.bin                            → config.cpp рядом
    DeBinarizer.exe x.rvmat                               → текст на месте, бинарник — копией в backup
    DeBinarizer.exe "P:\мод"                              все бинарные конфиги дерева

Только конфиги и их родня — по сигнатуре raP: config.bin → config.cpp, а
.rvmat, .bisurf, model.cfg, .sqm остаются под своим именем, и прежний бинарник
уходит копией в %USERPROFILE%\.kr_devtoolkit\backup (с --delete-source — не
сохраняется). Модели — [KR] Model Converter, PBO целиком — [KR] PBO Unpacker.
~~~

### `DellTools.cmd kr-imageset --help`

~~~text
usage: ImagesetEditor [-h] [--version]
                      {edds,atlas,unpack,info,read,write,pixels,game-path,refs}
                      ...

Командная строка TextureKit: EDDS и атласы без окна.

positional arguments:
  {edds,atlas,unpack,info,read,write,pixels,game-path,refs}
    edds                картинки → EDDS
    atlas               папка картинок → атлас .edds + .imageset
    unpack              атлас → PNG по спрайту
    info                состав и проблемы .imageset и .edds
    read                imageset целиком (для окна)
    write               записать imageset из JSON (для окна)
    pixels              текстура → RGBA-массив .npy (для окна)
    game-path           путь файла, по которому его ищет движок
    refs                файлы со ссылками на спрайт или сет

options:
  -h, --help            show this help message and exit
  --version             show program's version number and exit

    ImagesetEditor.exe edds icon.png                          EDDS рядом с картинкой
    ImagesetEditor.exe edds "P:\мод\data\icons" --out D:\x     папка (со вложенными), дерево сохраняется
    ImagesetEditor.exe edds icon.png --format DXT5            со сжатием (по умолчанию BGRA8, без потерь)
    ImagesetEditor.exe atlas "P:\мод\data\icons\src"          папка картинок → атлас .edds + .imageset
    ImagesetEditor.exe unpack "P:\мод\data\icons\x.imageset" --out D:\sprites
    ImagesetEditor.exe info x.imageset y.edds                 состав и проблемы

Картинки на вход — всё, что открывает Pillow: PNG, TGA, DDS, BMP, TIFF.
Готовый файл не перезаписывается без --overwrite; перезаписанный уходит копией
в %USERPROFILE%\.kr_devtoolkit\texture_backup\<дата>. Ошибки копятся и
выдаются списком — один битый файл остальные не останавливает.

Путь текстуры внутри .imageset — тот, по которому её ищет движок. Если атлас
ложится на диск P:, путь выводится сам (P:\мод\data\x.edds → мод/data/x.edds);
вне P: его надо дать ключом --texture-path.

--json — для окна и других программ: события строками JSON в stdout, отчёт для
человека — в stderr. Код выхода: 0 — всё сделано или пропущено, 1 — есть ошибки.

Для окна [KR] Imageset Editor (с --json): read ФАЙЛ — imageset {…, textures[].file,
vanilla, writable, refs_root}; write ФАЙЛ --from JSON [--backup-root ПАПКА] —
saved {path, backup}; pixels ТЕКСТУРА --out ФАЙЛ.npy — pixels {out, width,
height}; game-path ФАЙЛ — path {game}; refs ПАПКА --set ИМЯ [--sprite ИМЯ] —
ref {file, count}. Ванильные корни (P:\gui, P:\DZ, P:\scripts) — только чтение:
write отказывает.
~~~

### `DellTools.cmd kr-model --help`

~~~text
usage: ModelConverter [-h] [--version] [--delete-source] [--overwrite]
                      [--dry-run] [--json] [--jobs-file ФАЙЛ] [--wait]
                      [--suffix SUFFIX]
                      [ПУТЬ ...]

[KR] Model Converter: ODOL (бинаризованные P3D) → MLOD, с model.cfg.

positional arguments:
  ПУТЬ              файлы и папки (со вложенными)

options:
  -h, --help        show this help message and exit
  --version         show program's version number and exit
  --delete-source   удалить исходник насовсем, когда результат записан
  --overwrite       перезаписать готовые результаты (прежние — копией в
                    .kr_devtoolkit\backup)
  --dry-run         план без записи
  --json            события строками JSON в stdout
  --jobs-file ФАЙЛ  JSON-список исходников вместо путей (окно передаёт
                    отмеченное)
  --wait            не закрывать консоль, если были ошибки или предупреждения
                    (для меню проводника)
  --suffix SUFFIX   суффикс MLOD, когда исходник остаётся (по умолчанию _mlod;
                    пусто — на место ODOL, а ODOL копией в backup)

    ModelConverter.exe "P:\мод\data"                      MLOD рядом: x.p3d → x_mlod.p3d
    ModelConverter.exe x.p3d --delete-source              MLOD на место ODOL
    ModelConverter.exe x.p3d --suffix ""                  на место, ODOL — копией в backup

Классы моделей и скелеты для model.cfg восстанавливаются из ODOL и пишутся в
model.cfg папки модели. Если model.cfg там уже есть — классы дописываются, а
класс с тем же именем остаётся как был. Имя класса — имя получившегося файла:
x_mlod.p3d при сборке ищет класс x_mlod.
~~~

### `DellTools.cmd kr-sign --help`

~~~text
usage: AddonSigner [-h] [--version] {key-info,create-key,scan,sign} ...

Командная строка [KR] Addon Signer: ключи, состояние подписей PBO, подпись.

positional arguments:
  {key-info,create-key,scan,sign}

options:
  -h, --help            show this help message and exit
  --version             show program's version number and exit

    AddonSigner.exe key-info KR.biprivatekey               ключ читается? приватный?
    AddonSigner.exe create-key KR D:\keys                  пара KR.biprivatekey + KR.bikey
    AddonSigner.exe scan --key KR.biprivatekey D:\@Мод     найти PBO и проверить подписи
    AddonSigner.exe scan --key KR.biprivatekey D:\@Мод\addons\x.pbo   то же для одного PBO
    AddonSigner.exe sign --key KR.biprivatekey --jobs-file pbos.json

Окно [KR] Addon Signer зовёт эти команды с --json и читает события строками
JSON в stdout.

События (--json): key {name, private, error}, created {prv, pub}, found {pbos},
state {pbo, state, detail}, signatures {pbo, names}, progress {done, total},
backed_up {path}, problem {text}, done {ok, cancelled, backup}. Состояния:
ok, stale, missing, foreign, broken. Ctrl+Break —
мягкая остановка между PBO. Код выхода: 0 — сделано, 1 — ошибки или отказ.

Проверка подписи у обфусцированных PBO с миллионами записей идёт секундами,
поэтому результат помнится по размеру и дате PBO и подписи в файле --cache:
повторная проверка того же состояния — мгновенная.
~~~

### `DellTools.cmd kr-sound --help`

~~~text
usage: SoundConverter [-h] [--version] {ogg,info} ...

Командная строка SoundKit: WAV → OGG без сборки, заголовок OGG.

positional arguments:
  {ogg,info}
    ogg       WAV → OGG Vorbis как у ванили
    info      заголовок OGG: каналы, частота, битрейт, кодировщик

options:
  -h, --help  show this help message and exit
  --version   show program's version number and exit

    SoundConverter.exe ogg "P:\мод\sounds"                  OGG рядом с каждым WAV папки
    SoundConverter.exe ogg shot.wav step.wav                 отдельные файлы
    SoundConverter.exe ogg "P:\мод\sounds" --out D:\ogg      в другую папку, дерево сохраняется
    SoundConverter.exe ogg ... --dry-run                     план без записи
    SoundConverter.exe info shot.ogg                         каналы, частота, битрейт, кодировщик

Готовый OGG не перезаписывается без --overwrite; перезаписанный уходит копией в
%USERPROFILE%\.kr_devtoolkit\sound_backup\<дата>. Ошибки копятся и выдаются
списком, один битый WAV остальные не останавливает.

--json — для окна и других программ: по строке JSON на событие в stdout
(start, file, done), отчёт для человека — в stderr. --jobs-file — точный список
пар {"src", "out"} вместо путей (окно передаёт им отмеченное). Ctrl+Break
(процесс в своей группе) — мягкая остановка между файлами.

Код выхода: 0 — всё перегнано или пропущено, 1 — есть ошибки или остановлено.
~~~

### `DellTools.cmd kr-texture-edit --help`

~~~text
usage: TextureEditor [-h] [--version]
                     {resize,smdi,invert-green,split,convert,serve} ...

Командная строка [KR] Texture Editor.

positional arguments:
  {resize,smdi,invert-green,split,convert,serve}
    resize              длинная сторона — к выбранной, пропорции те же
    smdi                фильтр SMDI: блик к резкости по SpecularPower
    invert-green        зелёный канал наоборот (ось Y карты нормалей)
    split               каналы по отдельным файлам рядом
    convert             текстура в другой формат (по расширению --out)
    serve               для окна: запросы строками JSON в stdin

options:
  -h, --help            show this help message and exit
  --version             show program's version number and exit

    TextureEditor.exe resize "P:\мод\data" --side 1024     длинная сторона → 1024
    TextureEditor.exe smdi "P:\мод\data" --sp 75           фильтр SMDI по папке
    TextureEditor.exe invert-green x_nohq.paa                  зелёный наоборот
    TextureEditor.exe split x_smdi.paa                         каналы по файлам
    TextureEditor.exe convert x.paa --out x.png                в другой формат
    TextureEditor.exe serve                                    для окна

Всё, что переписывает файл, сперва кладёт оригинал в папку _backup рядом
(фильтр SMDI — в _smdi_backup); первый оригинал не перетирается никогда.
resize берёт файлы и папки (без подпапок), только стороны-степени двойки,
пропорции сохраняются. smdi берёт файлы с _smdi в имени; повторный прогон того
же файла пропускается.

--json — для окна и других программ: по строке JSON на событие в stdout.
События resize и smdi: file {path, name, state, note, …}, step {done, total},
done {…}. Ctrl+Break — мягкая остановка между файлами. Код выхода: 0 — сделано,
1 — ошибки.

serve — для окна: запросы строками JSON в stdin ({"id", "op", "args"}),
ответы — в stdout ({"id", "ok", "result"} или {"id", "ok": false, "kind",
"error"}); долгая операция шлёт {"id", "progress"}, {"op": "cancel", "of": id}
её останавливает. Пиксели — файлами .npy, путь в ответе.
~~~

### `DellTools.cmd kr-texture --help`

~~~text
usage: TextureConverter [-h] [--version] [--delete-source] [--overwrite]
                        [--dry-run] [--json] [--jobs-file ФАЙЛ] [--wait]
                        [--image-to {paa,edds}] [--texture-to {png,tga,dds}]
                        [--edds-format {BGRA8,DXT1,DXT5}]
                        [ПУТЬ ...]

[KR] Texture Converter: картинки ↔ PAA/EDDS.

positional arguments:
  ПУТЬ                  файлы и папки (со вложенными)

options:
  -h, --help            show this help message and exit
  --version             show program's version number and exit
  --delete-source       удалить исходник насовсем, когда результат записан
  --overwrite           перезаписать готовые результаты (прежние — копией в
                        .kr_devtoolkit\backup)
  --dry-run             план без записи
  --json                события строками JSON в stdout
  --jobs-file ФАЙЛ      JSON-список исходников вместо путей (окно передаёт
                        отмеченное)
  --wait                не закрывать консоль, если были ошибки или
                        предупреждения (для меню проводника)
  --image-to {paa,edds}
                        во что перегонять картинки (по умолчанию paa)
  --texture-to {png,tga,dds}
                        во что перегонять PAA и EDDS (по умолчанию png)
  --edds-format {BGRA8,DXT1,DXT5}
                        сжатие EDDS (по умолчанию BGRA8 — без потерь)

    TextureConverter.exe "P:\мод\data"                     png/tga/dds/jpg → PAA, PAA/EDDS → PNG
    TextureConverter.exe x_co.png --image-to edds          картинка → EDDS
    TextureConverter.exe x_co.paa --texture-to tga         PAA → TGA

Картинки (png, tga, dds, jpg, jpeg) идут в PAA или EDDS, текстуры (paa, edds) —
в png, tga или dds; оба направления — за один прогон. Тип сжатия PAA задаёт
суффикс имени, как у ImageToPAA (_co → DXT1, _ca → DXT5, _nohq → DXT5 со
свизлом …, таблица профилей по суффиксу); выбранный тип виден в отчёте.
~~~

### `DellTools.cmd kr-unpack --help`

~~~text
usage: PboUnpacker [-h] [--version] [--delete-source] [--overwrite]
                   [--dry-run] [--json] [--jobs-file ФАЙЛ] [--wait]
                   [--layout {prefix,flat}]
                   [ПУТЬ ...]

[KR] PBO Unpacker: распаковка PBO целиком — до исходника, который можно править.

positional arguments:
  ПУТЬ                  файлы и папки (со вложенными)

options:
  -h, --help            show this help message and exit
  --version             show program's version number and exit
  --delete-source       удалить исходник насовсем, когда результат записан
  --overwrite           перезаписать готовые результаты (прежние — копией в
                        .kr_devtoolkit\backup)
  --dry-run             план без записи
  --json                события строками JSON в stdout
  --jobs-file ФАЙЛ      JSON-список исходников вместо путей (окно передаёт
                        отмеченное)
  --wait                не закрывать консоль, если были ошибки или
                        предупреждения (для меню проводника)
  --layout {prefix,flat}
                        куда класть файлы: prefix — x\<путь из префикса>\… (по
                        умолчанию), flat — прямо в папку x

    PboUnpacker.exe x.pbo                                 → папка x рядом
    PboUnpacker.exe "D:\@Мод\Addons"                       все PBO папки
    PboUnpacker.exe x.pbo --delete-source                 и PBO удалить

D:\mods\x.pbo → D:\mods\x\<путь из префикса>\: дерево такое, каким его видит
движок, и пути в конфигах сходятся с диском. $PBOPREFIX$.txt — в корне аддона
(папке префикса): там его ищут сборщики. Префикса нет — файлы прямо в x\.
--layout flat — всегда прямо в x\ (по умолчанию prefix).

Дальше по дереву:
1. бинарные конфиги → текст, как [KR] DeBinarizer (config.bin → config.cpp,
   .rvmat и прочие — на месте);
2. ODOL → MLOD на месте, как [KR] Model Converter (имя то же — классы
   model.cfg с ним сходятся);
3. model.cfg каждой папки с моделями — восстановлен из ODOL; если в PBO он
   уже был — классы дописываются.

Что не вышло, остаётся как лежало в PBO и попадает в отчёт: недоконвертированный
файл лучше потерянного.
~~~

### `DellTools.cmd layout-check --help`

~~~text
usage: parse.py [-h] [-o OUT] [--out-dir OUT_DIR] [--layout-root LAYOUT_ROOT]
                [--source-root SOURCE_ROOT] [--check]
                [--canvas-width CANVAS_WIDTH] [--canvas-height CANVAS_HEIGHT]
                layouts [layouts ...]

Parse DayZ .layout files into renderer v2 LayoutDoc JSON.

positional arguments:
  layouts               layout path(s), or names under --layout-root

options:
  -h, --help            show this help message and exit
  -o OUT, --out OUT     output JSON path; valid only with one input. If
                        omitted, JSON is printed to stdout
  --out-dir OUT_DIR     output directory for multiple inputs; writes
                        <layout>.layout.json files
  --layout-root LAYOUT_ROOT
                        directory used to resolve relative layout names; can
                        be repeated
  --source-root SOURCE_ROOT
                        root used to make source.path relative in emitted JSON
  --check               parse inputs and print OK lines without writing JSON
  --canvas-width CANVAS_WIDTH
  --canvas-height CANVAS_HEIGHT
~~~

### `DellTools.cmd layout-diff --help`

~~~text
usage: diff.py [-h] --observed OBSERVED [--expected EXPECTED]
               [--scenario SCENARIO] --report REPORT

Compare semantic DayZ UI renders and detect offline defects.

options:
  -h, --help           show this help message and exit
  --observed OBSERVED
  --expected EXPECTED
  --scenario SCENARIO
  --report REPORT

Cycle: render the scenario, run diff, edit each reported layout source, render
again, and repeat until verdict=PASS.
~~~

### `DellTools.cmd layout-forge --help`

~~~text
layout-forge: Use the existing Dell Layout Forge command adapter
Configure DELL_AGENTIC_SCRIPTS for the local backend.
health | inspect | apply | preview | verify
~~~

### `DellTools.cmd layout-framework --help`

~~~text
layout-framework: Import or export through the LayoutStudio portable framework
Configure DELL_LAYOUT_STUDIO_ROOT for the local backend.
Read one import or export request as JSON from stdin.
~~~

### `DellTools.cmd layout-ids --help`

~~~text
usage: widget_ids.py derive [-h] [--json] layout

positional arguments:
  layout      layout path

options:
  -h, --help  show this help message and exit
  --json      emit JSON
~~~

### `DellTools.cmd layout-preview --help`

~~~text
usage: dayz-layout-viewer [-h] [-o OUT] [--layout-root LAYOUT_ROOT] layout

Emit a self-contained HTML preview of a DayZ .layout at four viewports.
Structural approximation; not the engine.

positional arguments:
  layout                layout path, or a name under --layout-root

options:
  -h, --help            show this help message and exit
  -o OUT, --out OUT     output HTML path; default: <layout>.preview.html
  --layout-root LAYOUT_ROOT
                        directory used to resolve a relative layout name; can
                        be repeated
~~~

### `DellTools.cmd layout-scenario --help`

~~~text
usage: render.py [-h] --scenario SCENARIO [--state STATE] --viewport VIEWPORT
                 --out OUT [--report REPORT]

Emit a deterministic dayz-ui-render-v1 document.

options:
  -h, --help           show this help message and exit
  --scenario SCENARIO  scenario JSON path
  --state STATE        named scenario state
  --viewport VIEWPORT  render viewport WIDTHxHEIGHT
  --out OUT            write render JSON here
  --report REPORT      write the JSON report here
~~~

### `DellTools.cmd log-check --help`

~~~text
usage: script_log_check.py [-h] --addon-root ADDON_ROOT
                           [--dependency-catalog DEPENDENCY_CATALOG]
                           log

Classify DayZ engine script diagnostics by writable addon/dependency owner.

positional arguments:
  log

options:
  -h, --help            show this help message and exit
  --addon-root ADDON_ROOT
  --dependency-catalog DEPENDENCY_CATALOG
                        JSON file containing dependency_catalog
~~~

### `DellTools.cmd map-convert --help`

~~~text
map-convert: Run the map-viewer dzconv terrain converter
Configure DELL_MAP_CONVERTER for the local backend.
~~~

### `DellTools.cmd model-catalog --help`

~~~text
model-catalog: Build the model catalog from local model/config data
Configure DELL_MODEL_CATALOG_ROOT for the local backend.
~~~

### `DellTools.cmd model-extract --help`

~~~text
model-extract: Extract only P3D entries from a local PBO
Configure DELL_MODEL_CATALOG_ROOT for the local backend.
<archive.pbo> <output-directory>
~~~

### `DellTools.cmd navmesh --help`

~~~text
usage: compare_navmesh.py [-h] --old-nm OLD_NM --new-nm NEW_NM --out OUT
                          [--old-terrain OLD_TERRAIN]
                          [--new-terrain NEW_TERRAIN] [--cell-m CELL_M]
                          [--local-m LOCAL_M] [--routes ROUTES]

Compare two DayZ .nm navmeshes tile by tile: structure, not bytes.

options:
  -h, --help            show this help message and exit
  --old-nm OLD_NM       the accepted navmesh
  --new-nm NEW_NM       the navmesh to judge
  --out OUT             the JSON report to create; must not exist
  --old-terrain OLD_TERRAIN
                        NPZ with the 'heights' the old mesh was built from
  --new-terrain NEW_TERRAIN
                        NPZ with the 'heights' the new mesh was built from
  --cell-m CELL_M       terrain cell size in metres (required with the terrain
                        inputs)
  --local-m LOCAL_M     largest distance from a terrain edit that counts as
                        local (default 100; terrain inputs only)
  --routes ROUTES       route file, one id;x y z;x y z per line
~~~

### `DellTools.cmd observer-build --help`

~~~text
observer-build: Build a World Observer PBO from its local checkout
Configure DELL_WORLD_OBSERVER_ROOT for the local backend.
Build the PBO from the explicitly configured World Observer checkout.
~~~

### `DellTools.cmd odol-diff --help`

~~~text
usage: dayz-odol-strict diff [-h] [--json JSON_OUTPUT] reference candidate

positional arguments:
  reference
  candidate

options:
  -h, --help          show this help message and exit
  --json JSON_OUTPUT
~~~

### `DellTools.cmd odol-inspect --help`

~~~text
usage: dayz-odol-strict inspect [-h] [--backend-root BACKEND_ROOT]
                                [--backend-manifest BACKEND_MANIFEST]
                                [--json JSON_OUTPUT]
                                file

positional arguments:
  file

options:
  -h, --help            show this help message and exit
  --backend-root BACKEND_ROOT
  --backend-manifest BACKEND_MANIFEST
  --json JSON_OUTPUT
~~~

### `DellTools.cmd p3d-diff --help`

~~~text
usage: python -m py3d diff [-h] a b

positional arguments:
  a
  b

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd p3d-html --help`

~~~text
usage: dayz-3d-viewer build-viewer [-h] [--textures TEXTURES [TEXTURES ...]]
                                   [--rvmats RVMATS [RVMATS ...]]
                                   [--output OUTPUT] [--name NAME]
                                   [--mode {embedded,web}] [--no-viewer] [-v]
                                   p3d

positional arguments:
  p3d

options:
  -h, --help            show this help message and exit
  --textures TEXTURES [TEXTURES ...]
  --rvmats RVMATS [RVMATS ...]
  --output OUTPUT
  --name NAME
  --mode {embedded,web}
  --no-viewer
  -v, --verbose
~~~

### `DellTools.cmd p3d-info --help`

~~~text
usage: python -m py3d info [-h] file

positional arguments:
  file

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd p3d-preflight --help`

~~~text
usage: dayz-model-preflight check [-h] --contract CONTRACT
                                  [--json JSON_OUTPUT]
                                  model

positional arguments:
  model

options:
  -h, --help           show this help message and exit
  --contract CONTRACT
  --json JSON_OUTPUT
~~~

### `DellTools.cmd p3d-to-glb --help`

~~~text
usage: dayz-3d-viewer p3d-to-glb [-h] [--textures TEXTURES] [--info] [-v]
                                 input [output]

positional arguments:
  input
  output

options:
  -h, --help           show this help message and exit
  --textures TEXTURES
  --info
  -v, --verbose
~~~

### `DellTools.cmd p3d-validate --help`

~~~text
usage: python -m py3d validate [-h] [--normals-budget NORMALS_BUDGET]
                               [--normals-severity {WARN,ERROR}]
                               file

positional arguments:
  file

options:
  -h, --help            show this help message and exit
  --normals-budget NORMALS_BUDGET
  --normals-severity {WARN,ERROR}
~~~

### `DellTools.cmd pbo-catalog --help`

~~~text
pbo-catalog: Find addon dependencies in the existing PBO index
Configure DELL_AGENTIC_SCRIPTS for the local backend.
~~~

### `DellTools.cmd pbo-diff --help`

~~~text
usage: pbo_diff.py [-h] --old OLD --new NEW --out OUT [--ignore-prefix PREFIX]

Compare the entries of two uncompressed PBOs by SHA-256, and their header
properties.

options:
  -h, --help            show this help message and exit
  --old OLD             the PBO before the change
  --new NEW             the PBO after the change
  --out OUT             the JSON report to create; must not exist
  --ignore-prefix PREFIX
                        leave entries under this name prefix out of
                        differing_not_ignored (repeatable; / or \, any case);
                        differing still lists them
~~~

### `DellTools.cmd qts --help`

~~~text
KR QTS — внешнее управление

Использование:
  qtsctl [команда] [аргументы]

Правило знаков:
  «-» — ровно это: задать значение, заменить список, выключить флаг.
  «+» — сверх того, что есть: добавить к списку, включить флаг.
  Пресет — база, аргументы — накладка на один запуск: в пресет они не
  записываются.

Примеры:
  Собрать изменённое и поднять сервер:
    qtsctl -preset dev +server +pack
  Поднять сервер и клиент с файлпатчингом, не пересобирая:
    qtsctl -preset dev +server +client +cFilePatching +sFilePatching -pack
  Подключить мод сверх пресета:
    qtsctl -preset dev +server +mod=@KR_Test +pack
  Собрать новый мод из сорсов и подключить:
    qtsctl -preset dev +server +mod=F:\Builds\@KR_New +src=P:\KR\NewFeature
  Перезапустить сервер с пересборкой:
    qtsctl restart +server +pack
  Потушить:
    qtsctl stop

Команды:
  launch   Поднять сервер и клиент по пресету.
  restart  Потушить и поднять снова.
  stop     Потушить.
  status   Что сейчас работает.
  show     Показать окно программы.
  quit     Завершить программу.
  help     Эта справка.

Разделы справки:
  -help commands  Команды
  -help basic     Что запускаем
  -help mods      Моды и сорсы
  -help pack      Запаковка
  -help params    Параметры клиента и сервера
  -help output    Ожидание и вывод
  -help exit      Коды возврата

  «-help -json» отдаёт то же самое машине: список команд и аргументов с
  типами.
~~~

### `DellTools.cmd remesh-gate --help`

~~~text
usage: dayz-auto-remesh gate [-h] --result RESULT [--max-tris MAX_TRIS]
                             [--max-p95 MAX_P95] [--max-pieces MAX_PIECES]

options:
  -h, --help            show this help message and exit
  --result RESULT
  --max-tris MAX_TRIS
  --max-p95 MAX_P95
  --max-pieces MAX_PIECES
~~~

### `DellTools.cmd remesh --help`

~~~text
usage: dayz-auto-remesh run [-h] --blender BLENDER --input INPUT --out-dir
                            OUT_DIR [--target-faces TARGET_FACES]
                            [--backend {smartremesh,open,AUTO,STABLE,CLOTH}]
                            [--sr-mode {AUTO,STABLE,CLOTH}]
                            [--bake-size {0,512,1024,2048,4096}]
                            [--profile-dir PROFILE_DIR] [--timeout TIMEOUT]
                            [--engine ENGINE] [--engine-sha256 ENGINE_SHA256]
                            [--engine-timeout ENGINE_TIMEOUT]
                            [--engine-budget ENGINE_BUDGET]
                            [--crease-candidates CREASE_CANDIDATES]
                            [--uv {auto,keep,new,none}]
                            [--solid {auto,off,force}]
                            [--holes-max-sides HOLES_MAX_SIDES]

options:
  -h, --help            show this help message and exit
  --blender BLENDER
  --input INPUT
  --out-dir OUT_DIR
  --target-faces TARGET_FACES
  --backend {smartremesh,open,AUTO,STABLE,CLOTH}
  --sr-mode {AUTO,STABLE,CLOTH}
  --bake-size {0,512,1024,2048,4096}
  --profile-dir PROFILE_DIR
  --timeout TIMEOUT
  --engine ENGINE       Instant Meshes executable (open backend)
  --engine-sha256 ENGINE_SHA256
  --engine-timeout ENGINE_TIMEOUT
  --engine-budget ENGINE_BUDGET
  --crease-candidates CREASE_CANDIDATES
  --uv {auto,keep,new,none}
  --solid {auto,off,force}
  --holes-max-sides HOLES_MAX_SIDES
~~~

### `DellTools.cmd runtime-status --help`

~~~text
usage: dell_cli.py runtime-status [-h] [--profile PROFILE]

options:
  -h, --help         show this help message and exit
  --profile PROFILE  JSON stdio profile or DELL_RUNTIME_PROFILE
~~~

### `DellTools.cmd runtime-stdio --help`

~~~text
usage: dell_cli.py runtime-stdio [-h] [--profile PROFILE]

options:
  -h, --help         show this help message and exit
  --profile PROFILE  JSON stdio profile or DELL_RUNTIME_PROFILE
~~~

### `DellTools.cmd rvmat-inspect --help`

~~~text
usage: dayz-3d-viewer parse-rvmat [-h] inputs [inputs ...]

positional arguments:
  inputs

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd semantic-index --help`

~~~text
semantic-index: Index and query local mod source symbols
Configure DELL_AGENTIC_SCRIPTS for the local backend.
~~~

### `DellTools.cmd server-admin-headless --help`

~~~text
server-admin-headless: Run the existing locally configured server administration agent
Configure DELL_SERVER_ADMIN_ROOT for the local backend.
Start the configured server-admin agent.
~~~

### `DellTools.cmd terrain-builder --help`

~~~text
usage: tbrunner.py [-h] [--tb-exe TB_EXE] COMMAND ...

EXPERIMENTAL, Windows only: drive a Terrain Builder this runner launched, by
Win32 messages.

positional arguments:
  COMMAND
    launch         start Terrain Builder without activating it and record its
                   pid
    windows        list the recorded instance's top windows and dialog
                   controls
    menu           print every menu leaf with its id; write menu.json next to
                   the state file
    command        refresh the menus and post one menu command
    dialog_file    type a path into the one open file dialog and press its OK
                   (id 1)
    dialog_button  press a button of the one open dialog BY ID (TB swaps Ok
                   and Cancel ids)
    wait_log       wait for a regex in the instance's .rpt log
    save_loop      post a save command COUNT times; passed counts a changed
                   .tv4p, Terrain Builder not taking the foreground, and no
                   dialog; foreground_same and cursor_same are reported per
                   iteration and do not count toward passed
    close          post WM_CLOSE to the frame
    probe          post every enabled leaf under a menu path prefix and cancel
                   what it opens ('A > B' prefix, or exact paths joined by |);
                   disposable instance only

options:
  -h, --help       show this help message and exit
  --tb-exe TB_EXE  DayZ Tools' Bin/TerrainBuilder/terrainBuilder.exe (default:
                   TBRUNNER_TB_EXE)
~~~

### `DellTools.cmd testbench --help`

~~~text
testbench: Run the existing DZ Testbench against a selected DayZServer setup
Configure DELL_TESTBENCH_ROOT for the local backend.
<PowerShell parameters from the DZ Testbench README>
~~~

### `DellTools.cmd validate --help`

~~~text
usage: script_validator.py [-h] [--terse] [--external-scripts DIR]
                           [--vanilla-root DIR] [--game-root DIR]
                           addon_root

positional arguments:
  addon_root

options:
  -h, --help            show this help message and exit
  --terse               Print the verdict on the first line, then one line per
                        finding, instead of the JSON report.
  --external-scripts DIR
                        Root of script that lives OUTSIDE the addon and calls
                        into it -- a mission folder, another mod. Repeatable.
                        Enables ES-EXTERNAL-CONSUMER-MISSING, which catches a
                        method removed from an addon class while an external
                        consumer still calls it. Its classes also count as
                        declared for ES-UNDEFINED-CLASS-REF: pass every
                        dependency mod (CF, ...) the addon's config.cpp
                        requires.
  --vanilla-root DIR    Vanilla scripts tree (default: DAYZ_VANILLA_ROOT, then
                        P:\scripts if present). Needed by ES-UNDEFINED-CLASS-
                        REF and ES-UNDEFINED-BUILTIN-METHOD; without it they
                        are reported as skipped in info, never as a finding,
                        ES-VARIABLE-NAMED-AS-TYPE judges only the addon's and
                        external roots' type names, and ES-SYNCVAR-CONTRACT
                        does not accept the DayZ 1.30
                        RegisterConstructionSyncVariables hook. Pass the
                        scripts of the build the addon runs on: see --game-
                        root.
  --game-root DIR       DayZ install folder of the game the addon runs on
                        (default: DAYZ_GAME_ROOT); its dta\scripts.pbo itself
                        also works. The vanilla tree is compared with that PBO
                        file by file, and VANILLA-ROOT-BUILD-MISMATCH fails
                        the run (exit 1) when --game-root is passed on the
                        command line or warns (exit 2) when it comes from
                        DAYZ_GAME_ROOT: the rules that read the vanilla tree
                        judge against the tree, not the game. Without either
                        nothing is compared.
~~~

### `DellTools.cmd vanilla --help`

~~~text
usage: dell_cli.py vanilla [-h] [--root ROOT | --yadz-root YADZ_ROOT] query

positional arguments:
  query

options:
  -h, --help            show this help message and exit
  --root ROOT           Local vanilla scripts directory
  --yadz-root YADZ_ROOT
                        YADZ directory containing dist/api.json
~~~

### `DellTools.cmd vehicle-proxy-audit --help`

~~~text
vehicle-proxy-audit: Audit vehicle proxies against a local manifest
Configure DELL_VEHICLE_PROXY_ROOT for the local backend.
~~~

### `DellTools.cmd vehicle-proxy-preview --help`

~~~text
vehicle-proxy-preview: Generate a vehicle proxy inspection preview
Configure DELL_VEHICLE_PROXY_ROOT for the local backend.
~~~

### `DellTools.cmd workshop --help`

~~~text
workshop: Validate or publish through the installed Dell Workshop Publisher
Configure DELL_WORKSHOP_EXE for the local backend.
~~~

### `DellTools.cmd world-craft-build --help`

~~~text
world-craft-build: Run the World Craft headless build example
Configure DELL_WORLD_CRAFT_BUILD for the local backend.
<source-or-project> <output> <mapping.dze> [mods...] [--map-id ID]
~~~

### `DellTools.cmd kr-imageset atlas --help`

~~~text
usage: ImagesetEditor atlas [-h] [--out ПАПКА|ФАЙЛ] [--name NAME]
                            [--texture-path TEXTURE_PATH]
                            [--format {BGRA8,DXT1,DXT5}] [--padding PADDING]
                            [--dry-run] [--json] [--overwrite]
                            ПАПКА

positional arguments:
  ПАПКА

options:
  -h, --help            show this help message and exit
  --out ПАПКА|ФАЙЛ      куда класть; без него — рядом с папкой
  --name NAME           имя сета (Name в .imageset, им ссылаются set:ИМЯ); без
                        него — имя папки
  --texture-path TEXTURE_PATH
                        путь текстуры для движка; на P: выводится сам
  --format {BGRA8,DXT1,DXT5}
  --padding PADDING     зазор между спрайтами, пикселей
  --dry-run             план без записи
  --json                события строками JSON в stdout
  --overwrite           заменить готовые файлы (прежние — копией в
                        texture_backup)
~~~

### `DellTools.cmd kr-imageset edds --help`

~~~text
usage: ImagesetEditor edds [-h] [--out ПАПКА] [--format {BGRA8,DXT1,DXT5}]
                           [--no-mips] [--dry-run] [--json] [--overwrite]
                           ПУТЬ [ПУТЬ ...]

positional arguments:
  ПУТЬ                  картинки и папки (со вложенными)

options:
  -h, --help            show this help message and exit
  --out ПАПКА           куда класть; без него — рядом с картинкой
  --format {BGRA8,DXT1,DXT5}
                        BGRA8 — без потерь (по умолчанию), DXT5/DXT1 — со
                        сжатием
  --no-mips             без мип-уровней
  --dry-run             план без записи
  --json                события строками JSON в stdout
  --overwrite           заменить готовые файлы (прежние — копией в
                        texture_backup)
~~~

### `DellTools.cmd kr-imageset game-path --help`

~~~text
usage: ImagesetEditor game-path [-h] [--json] ФАЙЛ

positional arguments:
  ФАЙЛ

options:
  -h, --help  show this help message and exit
  --json      события строками JSON в stdout
~~~

### `DellTools.cmd kr-imageset info --help`

~~~text
usage: ImagesetEditor info [-h] [--json] ФАЙЛ [ФАЙЛ ...]

positional arguments:
  ФАЙЛ

options:
  -h, --help  show this help message and exit
  --json      события строками JSON в stdout
~~~

### `DellTools.cmd kr-imageset pixels --help`

~~~text
usage: ImagesetEditor pixels [-h] --out ФАЙЛ.npy [--json] ТЕКСТУРА

positional arguments:
  ТЕКСТУРА

options:
  -h, --help      show this help message and exit
  --out ФАЙЛ.npy
  --json          события строками JSON в stdout
~~~

### `DellTools.cmd kr-imageset read --help`

~~~text
usage: ImagesetEditor read [-h] [--json] ФАЙЛ.imageset

positional arguments:
  ФАЙЛ.imageset

options:
  -h, --help     show this help message and exit
  --json         события строками JSON в stdout
~~~

### `DellTools.cmd kr-imageset refs --help`

~~~text
usage: ImagesetEditor refs [-h] --set ИМЯ [--sprite ИМЯ] [--json] ПАПКА

positional arguments:
  ПАПКА

options:
  -h, --help    show this help message and exit
  --set ИМЯ
  --sprite ИМЯ  без него — ссылки на любой спрайт сета
  --json        события строками JSON в stdout
~~~

### `DellTools.cmd kr-imageset unpack --help`

~~~text
usage: ImagesetEditor unpack [-h] [--out ПАПКА] [--x2] [--json] [--overwrite]
                             ФАЙЛ.imageset

positional arguments:
  ФАЙЛ.imageset

options:
  -h, --help     show this help message and exit
  --out ПАПКА    куда класть; без него — <имя>_sprites рядом
  --x2           резать текстуру @2x, а не обычную
  --json         события строками JSON в stdout
  --overwrite    заменить готовые файлы (прежние — копией в texture_backup)
~~~

### `DellTools.cmd kr-imageset write --help`

~~~text
usage: ImagesetEditor write [-h] --from JSON [--backup-root ПАПКА] [--json]
                            ФАЙЛ.imageset

positional arguments:
  ФАЙЛ.imageset

options:
  -h, --help           show this help message and exit
  --from JSON          файл с imageset как у read
  --backup-root ПАПКА  прежний файл — копией сюда (в папку с датой)
  --json               события строками JSON в stdout
~~~

### `DellTools.cmd kr-sign create-key --help`

~~~text
usage: AddonSigner create-key [-h] [--json] name folder

positional arguments:
  name        имя ключа
  folder      куда положить пару

options:
  -h, --help  show this help message and exit
  --json      события строками JSON в stdout
~~~

### `DellTools.cmd kr-sign key-info --help`

~~~text
usage: AddonSigner key-info [-h] [--json] path

positional arguments:
  path        .biprivatekey или .bikey

options:
  -h, --help  show this help message and exit
  --json      события строками JSON в stdout
~~~

### `DellTools.cmd kr-sign scan --help`

~~~text
usage: AddonSigner scan [-h] [--json] [--key KEY] [--cache CACHE]
                        ПАПКА_ИЛИ_PBO [ПАПКА_ИЛИ_PBO ...]

positional arguments:
  ПАПКА_ИЛИ_PBO

options:
  -h, --help     show this help message and exit
  --json         события строками JSON в stdout
  --key KEY      .biprivatekey (без него scan только перечисляет подписи)
  --cache CACHE  файл памяти проверок
~~~

### `DellTools.cmd kr-sign sign --help`

~~~text
usage: AddonSigner sign [-h] [--json] [--key KEY] [--cache CACHE] --jobs-file
                        JOBS_FILE [--backup BACKUP]

options:
  -h, --help            show this help message and exit
  --json                события строками JSON в stdout
  --key KEY             .biprivatekey (без него scan только перечисляет
                        подписи)
  --cache CACHE         файл памяти проверок
  --jobs-file JOBS_FILE
                        JSON-список PBO
  --backup BACKUP       куда класть прежние подписи
~~~

### `DellTools.cmd kr-sound info --help`

~~~text
usage: SoundConverter info [-h] ФАЙЛ [ФАЙЛ ...]

positional arguments:
  ФАЙЛ

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd kr-sound ogg --help`

~~~text
usage: SoundConverter ogg [-h] [--out ПАПКА] [--overwrite] [--dry-run]
                          [--json] [--jobs-file ФАЙЛ]
                          [ПУТЬ ...]

positional arguments:
  ПУТЬ              WAV-файлы и папки (со вложенными)

options:
  -h, --help        show this help message and exit
  --out ПАПКА       куда класть OGG; без него — рядом с WAV
  --overwrite       перезаписать готовые OGG (прежние — копией в sound_backup)
  --dry-run         план без записи
  --json            события строками JSON в stdout
  --jobs-file ФАЙЛ  JSON [{"src": …, "out": …}] вместо путей
~~~

### `DellTools.cmd kr-texture-edit convert --help`

~~~text
usage: TextureEditor convert [-h] --out ФАЙЛ [--level LEVEL] [--json] ФАЙЛ

positional arguments:
  ФАЙЛ

options:
  -h, --help     show this help message and exit
  --out ФАЙЛ
  --level LEVEL  уровень мип-цепочки
  --json         события строками JSON в stdout
~~~

### `DellTools.cmd kr-texture-edit invert-green --help`

~~~text
usage: TextureEditor invert-green [-h] [--json] ФАЙЛ

positional arguments:
  ФАЙЛ

options:
  -h, --help  show this help message and exit
  --json      события строками JSON в stdout
~~~

### `DellTools.cmd kr-texture-edit resize --help`

~~~text
usage: TextureEditor resize [-h] --side {256,512,1024,2048,4096}
                            [--jobs-file ФАЙЛ] [--json]
                            [ПУТЬ ...]

positional arguments:
  ПУТЬ                  файлы и папки (без подпапок)

options:
  -h, --help            show this help message and exit
  --side {256,512,1024,2048,4096}
  --jobs-file ФАЙЛ      JSON-список файлов вместо путей
  --json                события строками JSON в stdout
~~~

### `DellTools.cmd kr-texture-edit serve --help`

~~~text
usage: TextureEditor serve [-h]

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd kr-texture-edit smdi --help`

~~~text
usage: TextureEditor smdi [-h] [--sp SP] [--root ROOT] [--jobs-file ФАЙЛ]
                          [--json]
                          [ПУТЬ ...]

positional arguments:
  ПУТЬ              файлы и папки (без подпапок)

options:
  -h, --help        show this help message and exit
  --sp SP           SpecularPower из rvmat
  --root ROOT       папка, рядом с которой живут копии и журнал
  --jobs-file ФАЙЛ  JSON-список файлов вместо путей
  --json            события строками JSON в stdout
~~~

### `DellTools.cmd kr-texture-edit split --help`

~~~text
usage: TextureEditor split [-h] [--json] ФАЙЛ

positional arguments:
  ФАЙЛ

options:
  -h, --help  show this help message and exit
  --json      события строками JSON в stdout
~~~

### `DellTools.cmd list --help`

~~~text
usage: dell_cli.py list [-h] [--json]

options:
  -h, --help  show this help message and exit
  --json      Emit only machine-readable JSON
~~~

### `DellTools.cmd model-catalog --help (backend configured)`

~~~text
model-catalog: Build the model catalog from local model/config data
Configure DELL_MODEL_CATALOG_ROOT for the local backend.
~~~

### `DellTools.cmd qts -help basic`

~~~text
Что запускаем

  -preset=имя
        Пресет, который берётся за основу запуска.
  +server / -server
        Поднимать сервер. Минус — не поднимать, даже если так в пресете.
  +client / -client
        Поднимать клиент. Минус — не поднимать, даже если так в пресете.
  +hard / -hard
        Гасить принудительно, не дожидаясь корректного завершения. Минус —
        наоборот, только по-хорошему. Без знака — как настроено в программе.
  +start
        Поднять QTS, если он не запущен: окно не показывается, программа
        уходит в трей.
~~~

### `DellTools.cmd qts -help commands`

~~~text
Команды

  qtsctl launch
        Поднять сервер и клиент по пресету. Глагол можно не писать — команда
        без глагола означает запуск.
  qtsctl restart
        Потушить и поднять снова. Принимает те же аргументы, что и запуск.
        Если ничего не работало, просто поднимает.
  qtsctl stop
        Потушить. Без уточнения — всё, что работает; +server или +client —
        только их.
  qtsctl status
        Что сейчас работает. Стороны, состояние, ошибки скриптов, пути к
        логам.
  qtsctl show
        Показать окно программы.
  qtsctl quit
        Завершить программу. Запущенный сервер при этом продолжает работать —
        это отдельный процесс.
  qtsctl help
        Эта справка.
~~~

### `DellTools.cmd qts -help exit`

~~~text
Коды возврата

  0   всё запрошенное поднялось
  1   не понял аргументы
  2   нет пресета или программа не настроена
  3   запаковка не удалась
  4   сервер не поднялся за отведённое время
  5   клиент не поднялся
  6   упало уже после старта
  7   не удалось связаться с QTS

  Ошибки скриптов на код возврата не влияют никогда — они идут в отчёте
  отдельным списком, и что с ними делать, решает тот, кто запускал.
~~~

### `DellTools.cmd qts -help mods`

~~~text
Моды и сорсы

  +mod=A,B / -mod=A,B
        Моды на клиент и сервер. Плюс добавляет к пресету, минус заменяет
        список целиком.
  +serverMod=A,B / -serverMod=A,B
        То же, но только на сервер.
  +src=путь / -src=путь
        Папка сорсов последнего мода. Плюс привязывает, минус снимает. Явная
        форма: +src:@Мод=путь.
  -forget=@Мод
        Забыть запись о моде. Файлы не трогает никогда.
~~~

### `DellTools.cmd qts -help output`

~~~text
Ожидание и вывод

  -wait[=сек]
        Ждать готовности, не дольше указанного числа секунд. Для консоли
        включено по умолчанию.
  -timeout=сек
        Общий потолок ожидания. Запаковка считается отдельно.
  +detach
        Вернуть управление сразу, не дожидаясь готовности.
  -json
        Машинный отчёт вместо человеческого.
  -help[=раздел]
        Справка по разделу: commands, basic, mods, pack, params, output, exit.
~~~

### `DellTools.cmd qts -help pack`

~~~text
Запаковка

  +pack[=normal|full] / -pack
        Запаковать изменённые сорсы модов запуска. Минус — не паковать вовсе.
  +rebuild
        Пересобрать всё, а не только изменившееся.
~~~

### `DellTools.cmd qts -help params`

~~~text
Параметры клиента и сервера

Клиент:
  +cBattleye / -cBattleye   (только Diag)
        Включение/выключение BattlEye. Для Diag и локальной разработки ставьте
        0 (выключен).
  +cDoActionLog / -cDoActionLog   (только Diag)
        Подробный лог действий персонажа (только Diag).
  -cExtra=аргументы
        Дописать клиенту произвольные аргументы как есть.
  +cFilePatching / -cFilePatching
        Разрешает загружать распакованные файлы (сорсы) поверх PBO. Обязателен
        для отладки без запаковки. Diag-сборки обычно требуют 1.
  +cNewErrorsAreWarnings / -cNewErrorsAreWarnings   (только Diag)
        Новые ошибки скриптов считаются предупреждениями — игра не падает на
        них (только Diag).
  +cNoPause / -cNoPause
        Не ставить игру на паузу, когда окно свёрнуто/не в фокусе.
  -cScrDef=текст   (только Diag)
        Определения препроцессора для скриптов, например BITWISEDEBUG (только
        Diag).
  -name=текст
        Имя персонажа клиента.
  -password=текст
        Пароль сервера, если задан в serverDZ.cfg (password).
  +window / -window
        Запуск клиента в оконном режиме.

Сервер:
  +adminLog / -adminLog
        Пишет лог административных действий и попаданий (ADM-файл).
  -BEpath=текст
        Свой путь к файлам BattlEye.
  -cpuCount=N
        Число ядер CPU, которые разрешено использовать серверу.
  +doLogs / -doLogs
        Включает запись логов сервера (RPT, script.log) в папку профиля.
  +freezeCheck / -freezeCheck
        Следит за зависаниями сервера и пишет дамп при фризе.
  -limitFPS=N
        Ограничение FPS серверного цикла, максимум 200 (снижает нагрузку на
        CPU).
  +netLog / -netLog
        Включает лог сетевого трафика. Нужен редко, замедляет сервер.
  +sBattleye / -sBattleye   (только Diag)
        Включение/выключение BattlEye. Для Diag и локальной разработки ставьте
        0 (выключен).
  +sDoActionLog / -sDoActionLog   (только Diag)
        Подробный лог действий персонажа (только Diag).
  -sExtra=аргументы
        Дописать серверу произвольные аргументы как есть.
  +sFilePatching / -sFilePatching
        Разрешает загружать распакованные файлы (сорсы) поверх PBO. Обязателен
        для отладки без запаковки. Diag-сборки обычно требуют 1.
  +sNewErrorsAreWarnings / -sNewErrorsAreWarnings   (только Diag)
        Новые ошибки скриптов считаются предупреждениями — игра не падает на
        них (только Diag).
  +sNoPause / -sNoPause
        Не ставить игру на паузу, когда окно свёрнуто/не в фокусе.
  -sScrDef=текст   (только Diag)
        Определения препроцессора для скриптов, например BITWISEDEBUG (только
        Diag).
  -storage=текст
        Своя корневая папка для storage (persistence-файлы).

  Пустое значение снимает параметр, заданный в пресете: «-cScrDef=» означает
  «не передавать его вовсе».
~~~

### `DellTools.cmd terrain-builder close --help`

~~~text
usage: tbrunner.py close [-h]

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd terrain-builder command --help`

~~~text
usage: tbrunner.py command [-h] cmd_id

positional arguments:
  cmd_id

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd terrain-builder dialog_button --help`

~~~text
usage: tbrunner.py dialog_button [-h] button_id

positional arguments:
  button_id

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd terrain-builder dialog_file --help`

~~~text
usage: tbrunner.py dialog_file [-h] path

positional arguments:
  path

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd terrain-builder launch --help`

~~~text
usage: tbrunner.py launch [-h]

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd terrain-builder menu --help`

~~~text
usage: tbrunner.py menu [-h]

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd terrain-builder probe --help`

~~~text
usage: tbrunner.py probe [-h] prefix

positional arguments:
  prefix

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd terrain-builder save_loop --help`

~~~text
usage: tbrunner.py save_loop [-h] save_id tv4p count

positional arguments:
  save_id
  tv4p
  count

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd terrain-builder wait_log --help`

~~~text
usage: tbrunner.py wait_log [-h] pattern timeout

positional arguments:
  pattern
  timeout

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd terrain-builder windows --help`

~~~text
usage: tbrunner.py windows [-h]

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd knowledge --help`

~~~text
usage: dell_cli.py knowledge [-h] [--root ROOT] {configure,search,show} ...

positional arguments:
  {configure,search,show}
    configure           Save the local Knowledge Pack path
    search              Find relevant documents with line-numbered excerpts
    show                Read part of a named Markdown document

options:
  -h, --help            show this help message and exit
  --root ROOT           Override the locally configured Knowledge Pack
~~~

### `DellTools.cmd knowledge configure --help`

~~~text
usage: dell_cli.py knowledge configure [-h] directory

positional arguments:
  directory

options:
  -h, --help  show this help message and exit
~~~

### `DellTools.cmd knowledge search --help`

~~~text
usage: dell_cli.py knowledge search [-h]
                                    [--section {all,dell,knowledge,decisions,examples,sources}]
                                    [--limit 1..20] [--context 0..5]
                                    query

positional arguments:
  query

options:
  -h, --help            show this help message and exit
  --section {all,dell,knowledge,decisions,examples,sources}
  --limit 1..20
  --context 0..5
~~~

### `DellTools.cmd knowledge show --help`

~~~text
usage: dell_cli.py knowledge show [-h] [--line LINE] [--lines 1..120] path

positional arguments:
  path

options:
  -h, --help      show this help message and exit
  --line LINE
  --lines 1..120
~~~

### `DellTools.cmd describe --help`

~~~text
usage: DellTools.cmd describe [-h] --json command

Describe a command without running its backend

positional arguments:
  command     A command from list, or list, doctor, describe

options:
  -h, --help  show this help message and exit
  --json      Emit machine-readable JSON
~~~

### `DellTools.cmd doctor --help`

~~~text
usage: dell_cli.py doctor [-h]

options:
  -h, --help  show this help message and exit
~~~
