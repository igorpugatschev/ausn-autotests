#!/usr/bin/env python3
"""
Скрипт для импорта дашборда в Graylog через REST API.

Использование:
    python import_dashboard_to_graylog.py

Настройка:
    1. Задайте GRAYLOG_URL, GRAYLOG_USERNAME, GRAYLOG_PASSWORD
    2. Запустите скрипт
    3. Проверьте дашборд в Graylog UI

Требования:
    pip install requests
"""

import json
import os
from datetime import UTC
from datetime import datetime
from pathlib import Path

import requests


DASHBOARD_CONFIG_FILE = "docs/graylog_dashboard_config.json"
STREAM_ID = "69cc8c9568baabf3c1d2e0ea"  # ausn stream

# =============================================================================
# ФУНКЦИИ
# =============================================================================


def require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Required environment variable is not set: {name}")
    return value


def get_graylog_url() -> str:
    return require_env("GRAYLOG_URL").rstrip("/")


def get_graylog_auth() -> tuple:
    """Получить учетные данные для авторизации"""
    return (require_env("GRAYLOG_USERNAME"), require_env("GRAYLOG_PASSWORD"))


def check_graylog_connection() -> bool:
    """Проверить подключение к Graylog"""
    try:
        response = requests.get(
            f"{get_graylog_url()}/api/system",
            auth=get_graylog_auth(),
            timeout=10,
        )
    except requests.exceptions.RequestException as e:
        print(f"❌ Ошибка подключения: {e}")
        return False

    if response.status_code == 200:
        print("✅ Подключение к Graylog успешно!")
        data = response.json()
        print(f"   Версия: {data.get('version', 'Unknown')}")
        print(f"   Node ID: {data.get('node_id', 'Unknown')}")
        return True
    print(f"❌ Ошибка подключения: {response.status_code}")
    return False


def check_stream_exists(stream_id: str) -> bool:
    """Проверить существование стрима"""
    try:
        response = requests.get(
            f"{get_graylog_url()}/api/streams/{stream_id}",
            auth=get_graylog_auth(),
            timeout=10,
        )
    except requests.exceptions.RequestException as e:
        print(f"❌ Ошибка проверки стрима: {e}")
        return False

    if response.status_code == 200:
        print(f"✅ Стрим '{stream_id}' найден!")
        return True
    if response.status_code == 404:
        print(f"❌ Стрим '{stream_id}' не найден!")
        print("   Проверьте, что стрим 'ausn' существует в Graylog")
        return False
    print(f"❌ Ошибка проверки стрима: {response.status_code}")
    return False


def load_dashboard_config(config_file: str) -> dict | None:
    """Загрузить конфигурацию дашборда из JSON файла"""
    try:
        with Path(config_file).open(encoding="utf-8") as f:
            config = json.load(f)
    except FileNotFoundError:
        print(f"❌ Файл конфигурации не найден: {config_file}")
        return None
    except json.JSONDecodeError as e:
        print(f"❌ Ошибка парсинга JSON: {e}")
        return None

    print(f"✅ Конфигурация дашборда загружена из {config_file}")
    return config


def create_dashboard_granular(config: dict) -> str | None:
    """
    Создать дашборд через Graylog REST API (Granular API).

    Возвращает ID созданного дашборда или None.
    """
    dashboard_title = config["dashboard"]["title"]
    dashboard_description = config["dashboard"]["description"]

    # Формируем payload для создания дашборда
    # Примечание: Graylog 7.x использует новый формат dashboard
    payload = {
        "title": dashboard_title,
        "description": dashboard_description,
        "state": {
            "title": dashboard_title,
            "description": dashboard_description,
            "widgets": [],
            "formatting": {
                "showFormatting": False,
            },
        },
    }

    try:
        response = requests.post(
            f"{get_graylog_url()}/api/dashboards",
            auth=get_graylog_auth(),
            json=payload,
            timeout=30,
        )

        if response.status_code == 201:
            dashboard_id = response.json().get("id")
            print(f"✅ Дашборд создан! ID: {dashboard_id}")
            return dashboard_id
        print(f"❌ Ошибка создания дашборда: {response.status_code}")
        print(f"   Ответ: {response.text}")
    except requests.exceptions.RequestException as e:
        print(f"❌ Ошибка создания дашборда: {e}")
        return None

    return None


def create_dashboard_content_pack(config: dict) -> str | None:
    """
    Создать дашборд через Content Pack API.

    Content Packs - это рекомендуемый способ импорта/экспорта в Graylog.
    """
    dashboard_title = config["dashboard"]["title"]
    dashboard_description = config["dashboard"]["description"]

    # Создаём Content Pack
    content_pack = {
        "v": 1,
        "id": f"ausn-qa-monitoring-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}",
        "rev": 1,
        "name": dashboard_title,
        "description": dashboard_description,
        "entities": [
            {
                "id": "dashboard-1",
                "type": {
                    "name": "dashboard",
                    "version": "1",
                },
                "data": {
                    "title": dashboard_title,
                    "description": dashboard_description,
                    "state": {
                        "title": dashboard_title,
                        "description": dashboard_description,
                        "widgets": build_widgets_payload(config["dashboard"]["widgets"]),
                        "search": {
                            "queries": build_queries_payload(config["dashboard"]["saved_searches"]),
                            "timerange": config["dashboard"]["time_range"],
                        },
                    },
                },
            },
        ],
        "parameters": [],
    }

    try:
        # Шаг 1: Создать Content Pack
        response = requests.post(
            f"{get_graylog_url()}/api/contentpacks",
            auth=get_graylog_auth(),
            json=content_pack,
            timeout=30,
        )

        if response.status_code != 201:
            print(f"❌ Ошибка создания Content Pack: {response.status_code}")
            print(f"   Ответ: {response.text}")
            return None

        content_pack_id = response.json().get("id")
        print(f"✅ Content Pack создан! ID: {content_pack_id}")

        # Шаг 2: Установить Content Pack
        install_payload = {
            "parameters": {},
        }

        response = requests.post(
            f"{get_graylog_url()}/api/contentpacks/{content_pack_id}/installations",
            auth=get_graylog_auth(),
            json=install_payload,
            timeout=30,
        )

        if response.status_code == 201:
            print("✅ Content Pack установлен!")
            return content_pack_id
        print(f"❌ Ошибка установки Content Pack: {response.status_code}")

    except requests.exceptions.RequestException as e:
        print(f"❌ Ошибка работы с Content Pack: {e}")
        return None

    return None


def build_widgets_payload(widgets_config: list) -> list:
    """Преобразовать конфигурацию виджетов в формат Graylog"""
    widgets = []

    for widget_config in widgets_config:
        widget = {
            "id": widget_config["id"],
            "type": widget_config["type"].upper(),
            "title": widget_config["title"],
            "config": {
                "query": widget_config["query"],
                "stream_id": widget_config.get("stream_id"),
                "timerange": {"type": "relative", "range": 3600},
            },
        }

        # Добавляем специфичные настройки для разных типов виджетов
        widget_type = widget_config["type"]

        if widget_type == "value_list":
            widget["config"].update(
                {
                    "limit": widget_config["config"]["limit"],
                    "sort": widget_config["config"].get("sort", "DESC"),
                    "columns": [
                        {"field": widget_config["config"]["group_by"], "header": widget_config["config"]["group_by"]},
                    ],
                    "metrics": [
                        {"function": widget_config["config"]["metric"]},
                    ],
                },
            )
        elif widget_type == "bar_chart":
            widget["config"].update(
                {
                    "limit": widget_config["config"]["limit"],
                    "series": [
                        {"function": widget_config["config"]["metric"]},
                    ],
                    "rowPivots": [
                        {"field": widget_config["config"]["group_by"]},
                    ],
                },
            )
        elif widget_type == "data_table":
            widget["config"].update(
                {
                    "limit": widget_config["config"]["limit"],
                    "sort": [{"field": "timestamp", "direction": "DESC"}],
                    "columns": widget_config["config"]["columns"],
                },
            )

        widgets.append(widget)

    return widgets


def build_queries_payload(saved_searches: list) -> list:
    """Преобразовать saved searches в формат Graylog"""
    queries = []

    for search in saved_searches:
        query = {
            "id": search["id"],
            "title": search["title"],
            "query": search["query"],
            "filter": None,
            "timerange": {"type": "relative", "range": 3600},
        }
        queries.append(query)

    return queries


def print_manual_instructions(config: dict):
    """Вывести инструкцию по ручному созданию дашборда"""
    print("\n" + "=" * 80)
    print("📋 ИНСТРУКЦИЯ ПО РУЧНОМУ СОЗДАНИЮ ДАШБОРДА")
    print("=" * 80)
    print()
    print("Если автоматический импорт не сработал, выполните следующие шаги:")
    print()
    print(f"1. Откройте Graylog UI: {get_graylog_url()}")
    print("2. Перейдите в Dashboards → Create Dashboard")
    print(f"3. Введите название: '{config['dashboard']['title']}'")
    print(f"4. Введите описание: '{config['dashboard']['description']}'")
    print("5. Нажмите Save")
    print()
    print("6. Добавьте виджеты (нажмите Add Widget):")
    print()

    for i, widget in enumerate(config["dashboard"]["widgets"], 1):
        print(f"   {i:2}. {widget['title']}")
        print(f"       Тип: {widget['type']}")
        print(f"       Query: {widget['query']}")
        if "config" in widget:
            cfg = widget["config"]
            if "group_by" in cfg:
                print(f"       Group By: {cfg['group_by']}")
            if "metric" in cfg:
                print(f"       Metric: {cfg['metric']}")
            if "limit" in cfg:
                print(f"       Limit: {cfg['limit']}")
        print()

    print("7. Настройте Refresh Interval: 30 секунд")
    print("8. Сохраните дашборд")
    print()
    print("=" * 80)


def print_saved_searches_instructions(config: dict):
    """Вывести инструкцию по созданию saved searches"""
    print("\n" + "=" * 80)
    print("📋 ИНСТРУКЦИЯ ПО СОЗДАНИЮ SAVED SEARCHES")
    print("=" * 80)
    print()

    for search in config["dashboard"]["saved_searches"]:
        print(f"• {search['title']}")
        print(f"  Query: {search['query']}")
        print(f"  Описание: {search['description']}")
        print()

    print("Для создания:")
    print("1. Перейдите в Search")
    print("2. Введите query")
    print("3. Выберите стрим: ausn")
    print("4. Нажмите Save As → Введите название")
    print()
    print("=" * 80)


# =============================================================================
# ОСНОВНАЯ ФУНКЦИЯ
# =============================================================================


def main():
    """Основная функция импорта дашборда"""
    print("=" * 80)
    print("🔧 ИМПОРТ ДАШБОРДА GRAYLOG")
    print("=" * 80)
    print()

    try:
        graylog_url = get_graylog_url()
        get_graylog_auth()
    except RuntimeError as e:
        print(f"\n❌ {e}")
        return

    # Шаг 1: Проверка подключения
    print("📡 Проверка подключения к Graylog...")
    if not check_graylog_connection():
        print("\n❌ Не удалось подключиться к Graylog!")
        print("   Проверьте URL, имя пользователя и пароль.")
        return

    print()

    # Шаг 2: Проверка стрима
    print("📊 Проверка стрима...")
    if not check_stream_exists(STREAM_ID):
        print("\n❌ Стрим не найден!")
        print("   Убедитесь, что стрим 'ausn' существует в Graylog.")
        return

    print()

    # Шаг 3: Загрузка конфигурации
    print("📁 Загрузка конфигурации дашборда...")
    config = load_dashboard_config(DASHBOARD_CONFIG_FILE)
    if not config:
        print("\n❌ Не удалось загрузить конфигурацию!")
        return

    print()

    # Шаг 4: Попытка автоматического создания
    print("🚀 Попытка автоматического создания дашборда...")
    print()

    # Попытка через Content Pack API
    dashboard_id = create_dashboard_content_pack(config)

    if dashboard_id:
        print("\n✅ Дашборд успешно создан!")
        print(f"   ID: {dashboard_id}")
        print(f"   URL: {graylog_url}/dashboards/{dashboard_id}")
    else:
        print("\n⚠️ Автоматическое создание не удалось.")
        print("   Попробуйте создать дашборд вручную.")

    # Шаг 5: Вывод инструкций
    print_manual_instructions(config)
    print_saved_searches_instructions(config)

    print("\n✅ Готово!")
    print()


if __name__ == "__main__":
    main()
