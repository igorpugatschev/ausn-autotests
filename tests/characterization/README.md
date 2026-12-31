# Characterization tests

Characterization-набор проверяет текущее поведение REST API на QA-стенде.

## Безопасный запуск по умолчанию

```powershell
.venv\Scripts\python.exe -m pytest tests\characterization -v
```

Команда запускает безопасные GET/error проверки. Модули
`test_golden_master_post.py` и `test_golden_master_put_delete.py` отмечены
маркером `managed_characterization` и по умолчанию пропускаются до создания
HTTP-клиента и выполнения запросов.

## Managed-запуск через CLI

```powershell
.venv\Scripts\python.exe -m pytest tests\characterization -v --run-managed-characterization
```

## Managed-запуск через переменную окружения

```powershell
$env:AUSN_QA_RUN_MANAGED_CHARACTERIZATION = "true"
.venv\Scripts\python.exe -m pytest tests\characterization -v
```

> Внимание: managed characterization выполняет POST, PUT и DELETE запросы и
> изменяет состояние общего QA-стенда. Запускайте его только при наличии
> согласованного окна и принадлежащих тесту данных. Обычный запуск не требует
> этого opt-in и не должен выполнять managed-запросы.

## Обновление snapshots

Обновление baseline всегда выполняется явно:

```powershell
.venv\Scripts\python.exe -m pytest tests\characterization -v --update-snapshots
```

Для managed-модулей дополнительно требуется один из opt-in способов выше.
