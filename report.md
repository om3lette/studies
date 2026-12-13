# Домашнее задание 6. Статический анализ и CI

## .flake8

Конфигурация `flake8` добавлена для избежания конфликтов конфигурации по умолчанию инструментов `flake8` и `black`.
За основу взята рекомендуемая в [документации black](https://black.readthedocs.io/en/stable/guides/using_black_with_other_tools.html) конфигурация с использованием [плагина Bugbear](https://github.com/PyCQA/flake8-bugbear).

## Результаты по истории Git

Black запускался пофайлово с `--check --diff`. Flake8 исключал `CCR001` через CLI до появления `.flake8`, затем читал конфигурацию снимка. Сложность проверялась отдельно с порогом 7. Vulture использовал белый список снимка при его наличии. Bandit проверял весь `src` без фильтрации. Исторический pytest запускался без Java-тестов, поскольку `server/` отсутствует в Git.

| Коммит                    |              Black | Flake8 | CCR001 | Pyrefly | Vulture | Bandit в src | pytest без Java     |
| ------------------------- | -----------------: | -----: | -----: | ------: | ------: | -----------: | ------------------- |
| `1264121` исходный проект | 7 + ошибка разбора |     58 |      4 |      39 |      38 |           12 | 3 ошибки сбора      |
| `7caf6c7` рецепты Just    | 7 + ошибка разбора |     58 |      4 |      39 |      38 |           12 | 3 ошибки сбора      |
| `1d08c0d` форматирование  |                  0 |     54 |      4 |      18 |      34 |           16 | 58 упали, 11 прошли |
| `3e966fb` Flake8          |                  0 |      0 |      4 |      15 |      27 |           17 | 69 прошли           |
| `3f7957a` сложность       |                  0 |      0 |      0 |      17 |      25 |           17 | 69 прошли           |
| `b64fd4b` типизация       |                  0 |      0 |      0 |       0 |      25 |           19 | 69 прошли           |
| `0d7cab9` мёртвый код     |                  0 |      0 |      0 |       0 |       0 |           15 | 69 прошли           |
| `383c29e` Bandit          |                  0 |      0 |      0 |       0 |       0 |            0 | 69 прошли           |
| `d0d794c` GitHub Actions  |                  0 |      0 |      0 |       0 |       0 |            0 | 69 прошли           |

После исправления отступов Bandit смог проверить `AccountManager.py`. Выделение общего обработчика ответов добавило две ошибки возврата `None` в Pyrefly. Проверки через `assert` временно устранили ошибки типов и добавили два сообщения `B101`.

## Black и Just

Just использует общий путь `src` и отдельные рецепты для форматирования, локальных проверок и CI. Исправление отступов в `AccountManager.py` восстановило сбор тестов. Black нормализовал пробелы, переносы, кавычки и окончания файлов. Из 69 собранных тестов 58 упали с ошибками, среди которых повторялся `NameError: name 'random' is not defined`. После правок Flake8 прошли все 69.

`pytest.ini` задаёт шаблоны сбора тестов и добавляет `src` в путь импорта. `.gitignore` исключает локальную среду и комплект Java-сервера. Добавленный шаблон `__pycache__` действует для новых файлов байткода.

```text
error: cannot format src/ru/hse/client/AccountManager.py: ... unindent does not match any outer indentation level (<unknown>, line 117)
would reformat src/ru/hse/OperationResponse.py
```

```text
black --check --diff src
12 files would be left unchanged.
```

## Flake8 и когнитивная сложность

| Диагностика                            | Исходный снимок → после Black | Решение                                                                                                                                                                                    |
| -------------------------------------- | ----------------------------: | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `E501`, `E203`                         |                35 → 35, 1 → 4 | `.flake8` задаёт ориентир 80 символов. Добавлен `flake8-bugbear` и включён `B950` для контроля длины строк. `E501` дублирует этот контроль, `E203` несовместим с пробелами Black в срезах. |
| `F401`                                 |                        7 → 11 | Удалены лишние импорты в `Account`, `AccountManager`, `OperationResponse` и `ApiClient`.                                                                                                   |
| `F821`                                 |                         2 → 2 | Добавлен импорт `random`, удалена отладочная ветка с неопределённым `timeout` и вызовом `time.sleep("5")`.                                                                                 |
| `W292`, `E303`, `E305`, `E999`, `W293` |        7 → 0, остальные 1 → 0 | Исправлены отступы и форматирование.                                                                                                                                                       |
| `B014`, `B042`                         |                      по 1 → 1 | Убран избыточный `ValueError` из обработчика `Exception`. `OperationException` передаёт ответ базовому конструктору, сохраняя `Exception.args`.                                            |

`E701` добавлен для совместимости стиля. Сообщений по нему в обоих прогонах было 0. Обычный `flake8 src` читает исключение `CCR001` из `.flake8`. Отдельный проход изолирован от этой настройки и правила `B950`.

```text
src/ru/hse/Account.py:15:13: F821 undefined name 'random'
src/ru/hse/client/ApiClient.py:31:16: F821 undefined name 'timeout'
```

```text
Account.py:25:5: CCR001 Cognitive complexity is too high (11 > 7)
Account.py:49:5: CCR001 Cognitive complexity is too high (8 > 7)
Account.py:69:5: CCR001 Cognitive complexity is too high (9 > 7)
OperationResponse.py:53:5: CCR001 Cognitive complexity is too high (8 > 7)
```

Общий разбор ответов `withdraw`, `deposit` и `get_balance` вынесен в `_normalize_balance_response`. Обработка специфичных для операций кодов осталась в вызывающих методах. Разбор тела `OperationResponse.from_string` вынесен в `_parse_body`. Удалены недостижимый возврат `42` и ветка `elif False`. Обе команды завершились с кодом 0 без диагностик.

```text
flake8 src
flake8 --isolated --select=CCR001 --max-cognitive-complexity=7 src
```

## Pyrefly

Использован исходный `pyrefly.toml`. После восстановления структуры `AccountManager` исчезли шесть ошибок разбора, 17 ошибок доступа к атрибутам и четыре ошибки путей возврата. Исправления Flake8 убрали два `unknown-name` и ошибку аргумента `time.sleep`.

| Оставшаяся диагностика                                                 | Исправление                                                                                                                                          |
| ---------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| `unsupported-operation`                                                | Список, изначально выведенный как `list[None]`, заменён выражением, создающим список строк. Позднее генератор удалён как неиспользуемый.             |
| `bad-return × 2`                                                       | Предопределённые ответы объявлены как `ClassVar["OperationResponse"]` и присвоены после определения класса.                                          |
| `not-callable`, `bad-function-definition`                              | `__str__` возвращает сформированную строку. Для `helper_function` добавлен `@staticmethod`, удалена недостижимая печать. Позднее удалён и сам метод. |
| `bad-argument-type × 3`                                                | Пароль проверяется перед регистрацией и входом. Активная сессия читается один раз и проверяется перед `logout`.                                      |
| `bad-argument-count × 2`, `missing-argument`, `unexpected-keyword × 2` | `OperationException` получает один объект `OperationResponse`.                                                                                       |
| `bad-override-param-name`                                              | Параметр `ApiClient.deposit` переименован в `balance` по интерфейсу. Поле HTTP-запроса называется `amount`.                                          |
| `bad-index × 3`                                                        | Возвращаемый тип `get_exceptions` уточнён до `list[OperationException]` для поддержки срезов.                                                        |

Аннотации `Optional[T]` приведены к единому виду `T | None`.

```text
ERROR Cannot set item in list[None] [unsupported-operation]
ERROR Expected a callable, got str [not-callable]
ERROR Cannot index into Collection[OperationException] [bad-index]
 INFO 17 errors
```

```text
pyrefly check src
 INFO 0 errors
```

## Vulture в исходном коде и тестах

Ранние сообщения Vulture включали ошибку разбора `AccountManager.py`, лишние импорты и недостижимые ветки. После этих исправлений в `src` оставалось 25 сообщений. Удалены генерация `_private_key`, методы `ping_server` и `ping` вместе с `IAuthorizationSource.ping` и импортом `subprocess`, невызываемый `Client.get_account_manager`, `helper_function` и восемь неиспользуемых экземпляров ответов. Класс `Client` временно внесён в белый список. Теперь Vulture находит обращения к нему в тестах.

Прогон `vulture src tests` без белого списка выдал 117 сообщений до правок и 84 после.

| Диагностика                                       |           До → после | Разбор                                                                                                                |
| ------------------------------------------------- | -------------------: | --------------------------------------------------------------------------------------------------------------------- |
| `return_value`, `side_effect`                     |       78 → 78, 5 → 5 | Атрибуты читаются динамически в `unittest.mock`.                                                                      |
| `server_for_tests`                                |                1 → 1 | Фикстуру вызывает pytest через `autouse=True`.                                                                        |
| `encoded_password`, `encodedIncorrect`, `manager` | 28 → 0, 3 → 0, 1 → 0 | Удалены неиспользуемые вычисления и присваивания. В двух интеграционных модулях также удалён импорт `AccountManager`. |
| `activeSession`                                   |                1 → 0 | Исправлено имя `active_session`, чтобы тест задавал сессию объекту вне локального кеша.                               |

В белый список внесены два атрибута моков и фикстура. Vulture сопоставляет атрибуты по имени во всей области сканирования. [Документация Vulture](https://github.com/jendrikseipp/vulture#handling-false-positives)

```text
tests/ru/hse/client/TestServerClientSystem.py:24: unused method 'server_for_tests' (60% confidence)
tests/ru/hse/client/TestServerlessAccountManagerAuth.py:21: unused variable 'encoded_password' (60% confidence)
tests/ru/hse/client/TestServerlessClientIntegrationAuth.py:148: unused attribute 'activeSession' (60% confidence)
```

Итоговый `vulture src tests vulture_whitelist.py` завершился с кодом 0 без диагностик.

## Bandit в исходном коде

| Диагностика                        | Исправление                                                                                                                                                                   |
| ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `B311 × 1`, `B404 × 1`, `B602 × 2` | Вместе с мёртвым кодом удалены генерация через `random.Random`, импорт `subprocess` и два вызова с `shell=True`.                                                              |
| `B403 × 1`                         | Исходящие JSON-совместимые тела переведены с `pickle` на JSON в режиме 4. Входящий режим 2 сохранён для ответов Java.                                                         |
| `B110 × 1`                         | Ошибки разбора `ValueError` и `RuntimeError` явно преобразуются в `UNDEFINED_ERROR`.                                                                                          |
| `B107 × 1`                         | Отсутствие пароля по умолчанию выражено через `None`.                                                                                                                         |
| `B101 × 5`                         | Обычные условия заменили `assert`. Отсутствующий пароль даёт `NULL_ARGUMENT`, отсутствующий источник авторизации даёт `CONNECTION_ERROR`, в том числе при `python -O`.        |
| `B113 × 6`, `B501 × 1`             | Все POST-запросы идут через `_post` с `timeout=10`, а `requests.Timeout` преобразуется в ошибку соединения. Удаление `verify=False` восстановило проверку сертификатов HTTPS. |

```text
>> Issue: [B110:try_except_pass] Try, Except, Pass detected.
>> Issue: [B113:request_without_timeout] Call to requests without timeout
```

```text
bandit -r src
Test results:
    No issues identified.
```

## Bandit в тестах

Сравнение `bandit -r tests` до правок и `bandit -r tests --ignore-nosec` после правок.

| Код            |    До → после | Разбор                                                                                                                                                                                               |
| -------------- | ------------: | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `B101`         |     142 → 142 | Утверждения pytest предусмотрены тестами. Правило исключено только из прогона `tests`.                                                                                                               |
| `B105`, `B311` | 33 → 0, 2 → 0 | Тестовые пароли и суффиксы логинов генерируются через `secrets.token_hex`. Повторный вход использует пароль регистрации, отрицательный сценарий использует другой пароль.                            |
| `B110`         |         2 → 0 | Процесс Java освобождается в `finally`. После `stop` при таймауте следуют `terminate` и при необходимости `kill`. Стандартные потоки наследуются, поэтому непрочитанные каналы не блокируют процесс. |
| `B404`, `B603` |  1 → 1, 1 → 1 | Адресные `# nosec` отмечают импорт `subprocess` и запуск локального JAR. Команда передаётся списком аргументов без оболочки и подстановки данных теста.                                              |
| `B607`         |         1 → 0 | Java и JAR запускаются по абсолютным путям. Отсутствие Java даёт явную ошибку фикстуры.                                                                                                              |

Ожидание порта использует `time.monotonic()`. `SERVER_URL` позволяет использовать внешний сервер. [Bandit B101](https://bandit.readthedocs.io/en/latest/plugins/b101_assert_used.html), [Bandit B603](https://bandit.readthedocs.io/en/latest/plugins/b603_subprocess_without_shell_equals_true.html)

```text
>> Issue: [B607:start_process_with_partial_path] Starting a process with a partial executable path
Total issues (by severity):
    Low: 182
```

```text
bandit -r tests --skip B101
Test results:
    No issues identified.
Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 2
```

## GitHub Actions и итоговая проверка

Workflow запускается на `push` и `pull_request`. Действия закреплены по SHA. Checkout использует `contents: read` без сохранения учётных данных. `uv` создаёт среду и устанавливает зависимости из `requirements.txt`, а `GITHUB_PATH` делает среду доступной следующим шагам. CI использует те же рецепты Just и передаёт аргументы для исключения двух Java-тестов. По умолчанию `just test` выполняет полный набор с лимитом 30 секунд.

Скрипт `.github/scripts/static_analysis.py` последовательно собирает stdout, stderr и коды возврата. Markdown добавляется в сводку прогона и загружается как артефакт. При ошибке любой проверки задание завершается с ненулевым кодом после сбора всех результатов.

Локальный прогон команды CI завершил все восемь шагов с кодом 0.

```text
Black
Flake8
Flake8 cognitive complexity
Pyrefly
Vulture (src and tests)
Bandit (src)
Bandit (tests)
Pytest — 69 passed in 0.42s
```

Полный локальный прогон с Java дал `71 passed in 6.25s`. Публикация артефакта выполняется при запуске workflow на GitHub.
