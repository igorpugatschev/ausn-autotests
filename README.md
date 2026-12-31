# 🚀 AUSN QA Project — Python Framework

> **Публичная портфолио-версия.** Внутренние адреса, учётные данные, имена заказчиков и персональные данные обезличены или удалены. История Git не содержит рабочих коммитов.


**Версия:** 2.3.0
**Дата:** 9 июня 2026 г.
**Статус:** ✅ Готов к использованию

Автоматизированный фреймворк для тестирования ПК АУСН (Автоматизированная Упрощённая Система Налогообложения).

---

## 🎯 Обзор

Фреймворк содержит pytest-автотесты, тестовые данные, Postman-коллекции и QA-документацию для ключевых функциональных групп ПК АУСН:

| Группа | Покрытие | Тестов |
|--------|----------|--------|
| docs/categorize-rules | ✅ правила categorizer | 90+ |
| tooling-wiki + tooling-test-cases | ✅ 16 задач админ-панели | 34 |
| use-cases-wiki + test-cases | ✅ UC0-25 | 52 UC tests |
| kafka-test-cases | ✅ 13 директорий | Kafka integration |
| kkt-test-cases | ✅ 21 тест-кейс | UC-10 |

---

## 📋 Содержание

1. [Быстрый старт](#быстрый-старт)
2. [Структура проекта](#структура-проекта)
3. [Установка](#установка)
4. [Настройка](#настройка)
5. [Запуск тестов](#запуск-тестов)
6. [Отчётность](#отчётность)
7. [Документация](#документация)

---

## 🏃 Быстрый старт

### 1. Установка зависимостей

```bash
# Создание виртуального окружения (опционально)
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Linux/Mac

# Установка зависимостей
pip install -r requirements.txt
```

### 2. Настройка окружения

```bash
# Копирование шаблона
cp .env.example .env

# Редактирование .env (указать актуальные данные)
notepad .env  # Windows
nano .env  # Linux/Mac
```

### 3. Запуск тестов

```bash
# Все тесты
pytest

# Тесты с отчётом Allure
pytest --alluredir=.reports/allure-results
allure serve .reports/allure-results

# Конкретный Use Case
pytest tests/api/test_uc01_dashboard.py -v

# Smoke тесты
pytest -m smoke
```

---

## 📁 Структура проекта

```
ausn-qa-project/
├── src/                          # Исходный код фреймворка
│   ├── clients/                  # HTTP, Database, Kafka клиенты
│   ├── models/                   # Pydantic/SQLAlchemy модели
│   ├── steps/                    # Шаги тестовых сценариев
│   ├── utils/                    # Утилиты
│   └── config/                   # Конфигурация
│
├── tests/                        # Тесты
│   ├── api/                     # API тесты по UC (UC-01...UC-24)
│   ├── kafka/                   # Kafka/categorizer тесты
│   ├── integration/             # Интеграционные тесты
│   ├── tooling/                 # Тесты админ-инструментов
│   └── characterization/        # Characterization тесты
│
├── scripts/                      # Утилиты и скрипты
│   ├── kafka/                   # Kafka утилиты (send_message, read_messages)
│   ├── tools/                   # Инструменты (validate_mapping, coverage)
│   └── runners/                 # Раннеры для категоризатора
│
├── docs/                         # Документация
│   ├── test-cases/              # Тест-кейсы (Markdown) по UC
│   ├── categorizer-wiki/       # Wiki categorizer (правила, архитектура)
│   │   └── categorize-rules/   # Документация правил (FSSP_*, etc)
│   ├── kafka-test-cases/        # Kafka тест-кейсы
│   ├── tooling-wiki/            # Admin Panel Backend документация
│   ├── tooling-test-cases/     # Тесты админ-инструментов
│   ├── kkt-test-cases/         # ККТ тесты (UC-10) + Known Issues
│   ├── use-cases-wiki/          # Use Cases из Confluence
│   └── wiki/                   # API reference, руководства
│
├── postman/                      # Postman-коллекции (вторичны относительно pytest)
│   └── collections/
│
├── data/                         # Тестовые fixtures для categorizer
│   ├── categorizer/            # JSON файлы по правилам
│   └── kafka_topics/           # Kafka message schemas
│
├── .env                          # Переменные окружения (НЕ КОММИТИТЬ)
├── .env.example                  # Шаблон переменных окружения для QA-фреймворка
├── pyproject.toml                # Зависимости и настройки
├── requirements.txt              # Pip зависимости
├── pytest.ini                   # Настройки pytest
├── ruff.toml                    # Настройки линтера
├── mypy.ini                     # Настройки типизации
└── README.md                    # Этот файл
```

---

## ⚙️ Установка

### Требования

- Python 3.12+
- pip 23.0+
- Доступ к тестовому окружению АУСН

### Пошаговая установка

```bash
# 1. Клонирование репозитория
git clone <repository-url>
cd ausn-qa-project

# 2. Создание виртуального окружения
python -m venv .venv

# 3. Активация окружения
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Linux/Mac

# 4. Установка зависимостей
pip install -r requirements.txt

# 5. Проверка установки
pytest --version
ruff --version
mypy --version
```

---

## 🔧 Настройка

### 1. Создание .env файла

```bash
cp .env.example .env
```

### 2. Заполнение переменных

Откройте `.env` и укажите актуальные значения для:
- **API Endpoints** — BASE_URL, FRONT_URL
- **Database** — DB_HOST, DB_PORT, DB_USER, DB_PASSWORD
- **Authentication** — AUTH_TOKEN_IP, AUTH_TOKEN_UL
- **AUSN_ROOT** — путь к папке с AUSN репозиториями

### 3. Проверка подключения

```bash
# Запуск тестового подключения
python -c "from src.config import settings; print(settings.BASE_URL)"
```

---

## 🧪 Запуск тестов

### Базовые команды

```bash
# Все тесты
pytest

# Тесты с выводом логов
pytest -v -s

# Тесты с покрытием
pytest --cov=src --cov-report=html

# Параллельный запуск (4 потока)
pytest -n 4

# Только smoke тесты
pytest -m smoke

# Тесты конкретного UC
pytest tests/api/test_uc01_dashboard.py
```

### Фильтрация тестов

```bash
# По маркеру
pytest -m smoke
pytest -m regression
pytest -m rest_api
pytest -m kafka

# По имени
pytest -k "dashboard"
pytest -k "test_uc_01"

# По директории
pytest tests/api/
pytest tests/kafka/
```

### Примеры запуска

```bash
# UC-1 Dashboard тесты
pytest tests/api/test_uc01_dashboard.py::test_dashboard_success -v

# UC-7 Operations с отчётом
pytest tests/api/test_uc07_operations.py --alluredir=.reports/allure-results

# Все тесты с покрытием и отчётом
pytest --cov=src --cov-report=html:.reports/coverage-html \
       --alluredir=.reports/allure-results
```

---

## 📊 Отчётность

### Allure Report

```bash
# Генерация отчёта
allure generate .reports/allure-results -o .reports/allure-report --clean

# Открытие отчёта
allure open .reports/allure-report

# Временный отчёт (auto-close)
allure serve .reports/allure-results
```

### Coverage Report

```bash
# HTML отчёт
pytest --cov=src --cov-report=html:.reports/coverage-html

# Открытие
start .reports/coverage-html/index.html  # Windows
open .reports/coverage-html/index.html   # Mac
xdg-open .reports/coverage-html/index.html  # Linux
```

### JUnit XML (для CI/CD)

```bash
pytest --junitxml=.reports/junit-results.xml
```

---

## 📚 Документация

### Основные документы

| Документ | Описание |
|----------|----------|
| `AGENTS.md` | Краткий указатель на агентное управление в `C:\Users\qa\CodexCLI` |
| `docs/test-cases/README.md` | Тест-кейсы по UC |
| `docs/categorizer-wiki/README.md` | Wiki categorizer |
| `docs/categorizer-wiki/categorize-rules/` | Правила категоризации (FSSP_*, SPECIAL_MARKUP_*) |
| `docs/tooling-wiki/README.md` | Admin Panel Backend |
| `docs/tooling-test-cases/` | Тесты админ-инструментов (36 тест-кейсов) |
| `docs/kkt-test-cases/README.md` | ККТ тесты (21 кейс) + Known Issues |
| `docs/use-cases-wiki/` | Use Cases из Confluence (UC0-25) |
| `docs/kafka-test-cases/` | Kafka тесты (UC2,4,5,7,15,16,19,20,21,22,23) |
| `docs/wiki/02_api_reference.md` | API reference |

### Команды Проверки

```bash
# Проверка кода
ruff check src/ tests/
ruff format src/ tests/
mypy src/ tests/

# Один тест
pytest tests/api/test_uc01_dashboard.py::TestUC01Dashboard::test_dashboard_success -v

# По маркеру
pytest -m uc7
pytest -m rest_api
pytest -m kafka
```

---

## 🔍 Линтинг и типизация

### Ruff (линтер)

```bash
# Проверка
ruff check src/ tests/

# Автоисправление
ruff check --fix src/ tests/

# Форматирование
ruff format src/ tests/
```

### MyPy (типизация)

```bash
# Проверка типов
mypy src/ tests/

# С отчётом
mypy src/ tests/ --html-report .reports/mypy-report
```

---

## 🚀 CI/CD

### GitLab CI

```yaml
test:
  image: python:3.12
  script:
    - pip install -r requirements.txt
    - ruff check src/ tests/
    - mypy src/ tests/
    - pytest --cov=src --alluredir=allure-results
  artifacts:
    reports:
      junit: .reports/junit-results.xml
      coverage_html: .reports/coverage-html/
    paths:
      - .reports/allure-report/
```

---

## 📞 Поддержка

### Ресурсы

- **Jira:** https://jira.example.internal
- **Confluence:** http://127.0.0.1:8090

---

## 📝 История изменений

| Версия | Дата | Изменения |
|--------|------|-----------|
| 2.3.0 | 09.06.2026 | Актуализация по завершённым задачам: categorizer FSSP_*, tooling-wiki, kkt Known Issues |
| 2.2.0 | 27.05.2026 | Удалены docker/, web_ui/; обновлена переносимость |
| 2.1.0 | 20.04.2026 | Web UI для запуска тестов |
| 2.0.0 | 31.03.2026 | Python фреймворк (pytest + httpx) |
| 1.0.0 | 20.03.2026 | Postman коллекции + Newman |

---

**🎉 ГОТОВО К ИСПОЛЬЗОВАНИЮ**
