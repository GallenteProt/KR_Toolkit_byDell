# Dell / DayZ: рабочий порядок агента и границы доказательств

Локальная памятка для Windows. Работай из каталога проекта. После установки через `Install-DellTools.ps1` открой новый терминал и перезапусти агент, чтобы подхватить пользовательский `PATH`. Если не меняешь `PATH`, замени `DellTools.cmd` на полный путь в кавычках, например `"D:\Tools\KR-Dell-CLI\DellTools.cmd"`. Команды ниже выполняй по одной в `cmd.exe`. В `.cmd`-сценарии используй `call`. `D:\EDIT_ME\...` и `ClassName.MethodName` заменяй реальными входами. Примеры рабочих фаз не означают разрешение запускать их в задаче только на документацию.

Коротко: `validate PASS` означает статику, `pbo-diff` с кодом `0` означает выполненное сравнение, а для `log-check` читай `compile_claim_allowed` и сверяй фактический прогон. Ни одна из этих проверок не подтверждает игровое поведение.

## 0. Разведка и границы задачи

Прочитай `AGENTS.md` и начни с глобальной справки: `-h`, `--help` и `-help` равнозначны. Для автоматизации разбирай JSON, а не текст справки:

```bat
DellTools.cmd -h
DellTools.cmd list --json
DellTools.cmd describe validate --json
DellTools.cmd describe pbo-diff --json
DellTools.cmd describe log-check --json
DellTools.cmd doctor
```

`list --json` перечисляет операции. `describe` не запускает бэкенд и возвращает код `0` для известной команды даже при `availability.available: false`. Проверь `route`, `availability.missing` и `configuration`. Они относятся к компонентам маршрута по умолчанию, а не к параметрам будущего вызова. Если есть `report`, прочитай поля, коды и ограничения доказательств до выполнения операции. В `doctor` `entry_found` и `runner_found` подтверждают наличие точки входа и интерпретатора, но не исправность бэкенда и его зависимостей.

Затем открой справку нужной команды и подкоманды. Встроенная справка и подсказка обёртки не всегда перечисляют аргументы установленного бэкенда. Если нужно совсем не запускать бэкенд, пользуйся `describe` и снимками в `CLI-REFERENCE.md`.

```bat
DellTools.cmd validate --help
DellTools.cmd knowledge search --help
```

Пиши только в разрешённые исходники и выделенную папку отчётов, используй явные пути вывода. Не меняй vanilla, зависимости, внешние checkout или пользовательскую конфигурацию ради зелёного отчёта. Не выгружай локальные исходники, конфиги, ключи, логи и MCP-профили наружу. Настраивай только нужный backend. Подтверди конкретную цель перед публикацией в Workshop, запуском администрирования сервера или работой с Terrain Builder. Без разрешения на соответствующую фазу не запускай сборку, игру и сервер.

## 1. Knowledge, vanilla и зависимости

```bat
DellTools.cmd knowledge search "compile_claim_allowed" --section dell
DellTools.cmd knowledge show "dell/agent-workflows.md" --line 1 --lines 20
DellTools.cmd knowledge search "RegisterConstructionSyncVariables"
DellTools.cmd vanilla "ClassName.MethodName" --root "D:\EDIT_ME\scripts"
DellTools.cmd vanilla "ClassName.MethodName" --yadz-root "D:\EDIT_ME\YADZ"
```

Для `show` подставь относительный путь и номер строки из поиска. Markdown даёт примеры, но не доказывает контракт API конкретной версии. Для объявления класса или `Класс.Метод` выбери один маршрут: дерево скриптов нужной сборки (`--root`) или локальный YADZ Diff с `dist/api.json` и Node.js (`--yadz-root`). Проверь версию индекса, прежде чем переносить вывод на установленную игру. Для локального дерева `vanilla` принимает `DAYZ_VANILLA_ROOT`, для индекса `YADZ_DIFF_HOME`; явный корень устраняет неоднозначность.

Сверь `CfgPatches.requiredAddons[]` в `config.cpp` с реальными зависимостями и найди их деревья скриптов, включая зависимости, необходимые для разрешения классов. Если в данной установке есть индекс, `pbo-catalog` помогает сопоставить имена патчей с PBO. Он требует `DELL_AGENTIC_SCRIPTS`; без backend его справка Dell показывает только подсказку настройки. Каталог PBO не заменяет корни скриптов для `validate`.

## 2. Статика до сборки и офлайн-доказательства по затронутым файлам

```bat
DellTools.cmd validate "D:\EDIT_ME\Addon" --vanilla-root "D:\EDIT_ME\scripts" --game-root "D:\EDIT_ME\DayZ" --external-scripts "D:\EDIT_ME\CF\Scripts" --external-scripts "D:\EDIT_ME\OtherMod\Scripts"
```

`--external-scripts` повторяй для каждого нужного дерева зависимости и, если есть, внешнего потребителя API (другой мод или миссия). Это не пути к PBO и не JSON каталога. Без vanilla часть правил пропускается (`info`); при отсутствии явного `--vanilla-root` валидатор проверяет `DAYZ_VANILLA_ROOT`, затем `P:\scripts`, если он есть. `--game-root` принимает каталог игры или её `dta\scripts.pbo` и сверяет дерево vanilla со сборкой. Несоответствие при явном `--game-root` даёт FAIL, при настройке через `DAYZ_GAME_ROOT` даёт предупреждение. Не выдавай проверку против чужого дерева за проверку API нужной версии.

Для штатного отчёта `validate`: `0` = `PASS`, `1` = `FAIL`, `2` = `WARN`. Сохраняй нативный код и JSON с находками, либо используй `--terse`, если нужен короткий вывод. Разбери предупреждения и пропуски до перехода дальше. `PASS` означает только результат статического анализатора, не компиляцию Enforce в DayZ.

**Модели и материалы:**

```bat
DellTools.cmd p3d-to-glb "D:\EDIT_ME\stage\model.p3d" "D:\EDIT_ME\out\model.glb"
DellTools.cmd rvmat-inspect "D:\EDIT_ME\stage\material.rvmat"
DellTools.cmd p3d-preflight "D:\EDIT_ME\stage\model.p3d" --contract "D:\EDIT_ME\contract.json" --json "D:\EDIT_ME\out\preflight.json"
DellTools.cmd kr-texture --texture-to png --dry-run "D:\EDIT_ME\stage\model_co.paa"
DellTools.cmd p3d-html "D:\EDIT_ME\stage\model.p3d" --textures "D:\EDIT_ME\stage" --rvmats "D:\EDIT_ME\stage" --output "D:\EDIT_ME\out\viewer"
DellTools.cmd odol-inspect "D:\EDIT_ME\binarized.p3d" --backend-root "D:\EDIT_ME\odol-reader" --json "D:\EDIT_ME\out\odol.json"
```

GLB/HTML для MLOD дают превью, `rvmat-inspect` показывает стадии и ссылки, а `p3d-preflight` проверяет конкретный контракт. Если HTML не читает сжатые PAA, скопируй нужные текстуры в staging, проверь план, затем повтори `kr-texture` без `--dry-run` только для копий. Не включай `--delete-source` или `--overwrite`. Положи модель и полученные PNG вместе, сохрани базовые имена текстур, исключи дубликаты имён в каталогах поиска и проверь, что превью нашло нужные файлы. ODOL проверяй отдельно: локальный ридер должен соответствовать закреплённому манифесту. `odol-inspect` даёт структурный отчёт, не проверяет отрисовку, физику или работу модели в игре.

**UI:**

```bat
DellTools.cmd layout-scenario --scenario "D:\EDIT_ME\ui\scenario.json" --viewport 1920x1080 --out "D:\EDIT_ME\out\render.json" --report "D:\EDIT_ME\out\render-report.json"
DellTools.cmd layout-diff --observed "D:\EDIT_ME\out\render.json" --scenario "D:\EDIT_ME\ui\scenario.json" --report "D:\EDIT_ME\out\layout-diff.json"
```

В `--observed` подавай JSON из `--out`, не из `--report`. Передай тот же сценарий явно и абсолютным путём: `layout-diff` разрешает относительный путь сценария от корня backend. Для сравнения с эталоном добавь `--expected` с эталонным render JSON для того же сценария, состояния и viewport. Смотри `verdict` и находки в отчёте, исправляй свой исходный `.layout`, затем повторяй сценарий и diff. `PASS` относится только к проверенному офлайн-сценарию, не к игровым шрифтам, обработчикам ввода или поведению UI в движке.

## 3. Планирование сборки и сравнение PBO

После статики, если сборка разрешена, для автономной упаковки используй `kr-build`: Dell делегирует упаковку KR. Для тестового пресета и жизненного цикла клиента/сервера используй QTS. Сначала прочитай `qts -help commands` и `qts -help pack`, затем проверь `qts status`, запиши выбранный пресет, стороны, PBO и пути к логам. Определи единственного ответственного за упаковку этого артефакта: после отдельной упаковки не запрашивай ещё одну в QTS, если пресет уже использует нужный PBO (`-pack` при разрешённом запуске). Не вызывай QTS без глагола: это может означать запуск.

```bat
DellTools.cmd qts -help commands
DellTools.cmd qts -help pack
DellTools.cmd qts status
DellTools.cmd kr-build "D:\EDIT_ME\Addon" "D:\EDIT_ME\out\candidate.pbo" --dry-run
DellTools.cmd pbo-diff --old "D:\EDIT_ME\baseline.pbo" --new "D:\EDIT_ME\out\candidate.pbo" --out "D:\EDIT_ME\out\pbo-diff.json"
```

`--dry-run` показывает план, не создаёт PBO. Сохрани baseline до разрешённой пересборки, сравнивай после неё именно полученный PBO. `pbo-diff` принимает два несжатых PBO и новый, ещё не существующий `--out`. Код `0` означает «отчёт создан», не «архивы равны». Код `1` означает отказ чтения/сравнения/записи, `2` означает ошибку использования. Проверь полный JSON: `only_old`, `only_new`, `differing`, `props_equal` и сами свойства заголовка. Повторяемый `--ignore-prefix` фильтрует только `differing_not_ignored`, полный список остаётся. Сравниваются содержимое записей и упорядоченные свойства заголовка, не побайтовая идентичность контейнеров, не метки времени записей и не компиляция скриптов.

## 4. Только после разрешённого запуска: логи и runtime

```bat
DellTools.cmd log-check "D:\EDIT_ME\logs\script.log" --addon-root "D:\EDIT_ME\Addon"
DellTools.cmd log-check "D:\EDIT_ME\logs\script.log" --addon-root "D:\EDIT_ME\Addon" --dependency-catalog "D:\EDIT_ME\deps.json"
DellTools.cmd runtime-status --profile "D:\EDIT_ME\local-runtime.json"
```

Для каждой нужной стороны используй лог **фактического** тестового сеанса с нужным PBO и набором модов. Запиши время начала, путь и идентичность лога до/после (например, размер, mtime и хеш), проверь новый сеанс и сторону. CLI `log-check` по умолчанию помечает логи старше 24 часов как устаревшие, но не сопоставляет файл с началом прогона или предыдущим снимком и не выделяет новый сегмент переиспользованного файла. Для неоднозначного лога не заявляй компиляцию, используй лог отдельного сеанса. Необязательный JSON `--dependency-catalog` нужен для атрибуции зависимостей по разрешённым записям `required_addons` в `dependency_catalog` (или в корне JSON), не для проверки их исходников.

Для разобранного отчёта `log-check`: `1` = `fail_current_addon`, `2` = `dependency_issue_read_only`, `0` возможен для `clean`, `warnings` или `unproven` (например, устаревший лог). Сверь `verdict`, `evidence_current`, `freshness`, `compile_side` и `compile_claim_allowed`. Даже `compile_claim_allowed: true` требует независимо подтвердить связь с данным прогоном и конкретной стороной, а не только свежий mtime. Ошибки зависимости эскалируй владельцу, не исправляй их в чужом checkout. Лог не доказывает игровую функциональность (`functional_claim_allowed: false`).

`runtime-status` инициализирует MCP из доверенного локального stdio-профиля, перечисляет инструменты и запрашивает `bridge_status`, если он доступен. Успешный вызов не значит, что игра отвечает: в самом `bridge_status` проверь идентичность, подключение и свежесть нужных игровых peers (сервер и/или клиент) именно для этого прогона по времени последнего обновления или признаку устаревания, который возвращает мост. Если профиль отсутствует, `bridge_status` не получен или нужный peer отсутствует, устарел, не соответствует прогону либо его свежесть нельзя подтвердить, не заявляй runtime-проверку. `runtime-stdio --profile` делегирует stdio существующему backend для MCP-клиента; это не команда старта игры и не проверка поведения. Функциональный вывод требует отдельного наблюдения сценария в игре.

В итогах разделяй: «статика/офлайн», «сравнение артефактов», «компиляция конкретной стороны в DayZ», «поведение в игре». Для каждой пройденной фазы укажи команду, нативный код, фактический verdict или находки и отчёт. Непройденные фазы и недостающие входы отмечай явно. Инвентарь, `doctor`, справка и исходники проверяют маршрут и семантику CLI, а не готовность конкретного прогона.
