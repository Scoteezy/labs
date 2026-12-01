# Запуск и запись

## Установка

Рабочая папка — корень репозитория Scoteezy/labs. Требуются Python 3.12 и пакеты из lab04/requirements.txt. Во время обработки изображения внешние сервисы не вызываются. Для GIF используется шрифт DejaVu Sans Mono, поставляемый вместе с Matplotlib.

```sh
python -m pip install -r lab04/requirements.txt
python -m lab13.record
python -m lab13.record --check
```

Скрипт записи использует свободные loopback-порты и временную SQLite. Рабочие пользовательские базы не участвуют. Он выполняет настоящие HTTP-вызовы и останавливает оба сервера. Получаются четыре файла.

| Файл | Назначение |
|---|---|
| results/walkthrough.json | Полные входы, ожидания, ответы, времена и проверочные хеши |
| results/walkthrough.txt | Читаемая расшифровка с выбранными полями |
| results/walkthrough.cast | Запись терминального вывода в формате asciinema v2 |
| results/walkthrough.gif | Анимация того же вывода |

Запись содержит паузы по две секунды после каждого ответа. Для другого интервала служит `--pause` от 0 до 5 секунд. Параметр `--out PATH` задаёт отдельную папку, например `python -m lab13.record --out reproduction/lab13`. Режим `--check` выполняет запросы без пауз и сверяет ответы с walkthrough.json. Для cast можно использовать совместимый проигрыватель, например `asciinema play lab13/results/walkthrough.cast`.

Скрипт пишет фактические отметки времени. При сравнении разных запусков исключаются recorded_at, created_at, elapsed_ms и длительность. GIF хранит интервалы с округлением до сотых долей секунды. В текстовой и визуальной расшифровке поля сокращены, полный JSON остаётся в протоколе.

## Чистая генерация данных

В новой копии репозитория установите зависимости и выполните команды.

```sh
python -m lab04.generate
python -m lab06.prepare --check
python -m lab09.experiment check
python -m lab13.record --check
python -m unittest lab13.test_alpha -v
```

Генератор должен восстановить опубликованный синтетический выпуск с тем же seed. Подготовка сверяет хеши и разбиение. Проверка эксперимента повторяет зафиксированное решение и пороги.

## Ручной показ

```sh
python -m lab13.server
```

В другом терминале можно проверить готовность и отправить пару.

```sh
curl -sS http://127.0.0.1:8767/health
curl -sS http://127.0.0.1:8767/pairs/PAIR001_01
curl -sS http://127.0.0.1:8767/inspect -H 'Content-Type: application/json' \
  --data-binary '{"record_id":"PAIR001_01","context":{"same_product":true,"frontal_view":true,"label_visible":true,"regions_aligned":true}}'
```

Original_url и candidate_url можно открыть на том же сервере. Для сохранения решения используйте POST /feedback с возвращённым inspection_id, новым event_id, actor=designer_demo, action=accept и кратким note. Контракт действий унаследован от [ЛР 12](../lab12/feedback_protocol.md).

Для контролируемого отказа запустите второй сервер на другом порту и с отдельной базой.

```sh
python -m lab13.server --port 8768 --db lab13/runtime/failure.sqlite --simulate-failure
```

При флаге решение детектора принудительно помечается недоступным в памяти. POST /inspect возвращает fallback и предлагает ручную проверку. Событие escalate сохраняется обычным путём. Для завершения работы нажмите Ctrl+C.
