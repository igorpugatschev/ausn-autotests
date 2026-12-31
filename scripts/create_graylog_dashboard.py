"""
Скрипт создания дашборда Graylog для мониторинга АУСН QA.

Использует Graylog REST API для импорта дашборда из конфигурационного файла.
Запускать изнутри сети, где доступен Graylog REST API.

Usage:
    set GRAYLOG_URL=http://graylog.example:9000
    set GRAYLOG_USERNAME=user
    set GRAYLOG_PASSWORD=secret
    python scripts/create_graylog_dashboard.py
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

import requests


def require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Required environment variable is not set: {name}")
    return value


class GraylogDashboardCreator:
    """Создание дашборда в Graylog через REST API."""

    def __init__(self, base_url: str, username: str, password: str):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.auth = (username, password)
        self.session.headers.update(
            {
                "X-Requested-By": "ausn-qa-project",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
        )

    def _api_url(self, path: str) -> str:
        return f"{self.base_url}/api{path}"

    def test_connection(self) -> bool:
        """Проверка подключения к Graylog API."""
        try:
            r = self.session.get(self._api_url("/system"), timeout=10)
        except requests.exceptions.ConnectionError as e:
            print(f"❌ Не удалось подключиться: {e}")
            return False
        except requests.exceptions.Timeout:
            print("❌ Таймаут подключения")
            return False

        if r.status_code == 200:
            data = r.json()
            print(f"✅ Подключено к Graylog {data.get('version', 'unknown')}")
            print(f"   Hostname: {data.get('hostname', 'unknown')}")
            print(f"   Node ID: {data.get('node_id', 'unknown')}")
            return True
        print(f"❌ Ошибка подключения: HTTP {r.status_code}")
        return False

    def load_config(self, config_path: str) -> dict[str, Any]:
        """Загрузка конфигурации дашборда из JSON файла."""
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Конфигурация не найдена: {config_path}")

        with path.open(encoding="utf-8") as f:
            return json.load(f)

    def create_dashboard(self, config: dict[str, Any]) -> str:
        """
        Создание дашборда через Graylog REST API.

        Graylog 7.x использует Views API для дашбордов.
        POST /api/views
        """
        dashboard = config["dashboard"]
        stream_id = dashboard["stream_id"]

        # Формируем payload для Views API (Graylog 5+)
        view_payload = {
            "title": dashboard["title"],
            "summary": dashboard["description"],
            "description": dashboard["description"],
            "properties": {},
            "requires": {},
            "owner": "",
            "state": {
                "69cc8c9568baabf3c1d2e0ea": self._build_view_state(dashboard),
            },
        }

        print(f"\n📋 Создание дашборда: {dashboard['title']}")
        print(f"   Stream: {stream_id}")
        print(f"   Виджетов: {len(dashboard['widgets'])}")
        print(f"   Saved searches: {len(dashboard.get('saved_searches', []))}")

        try:
            r = self.session.post(
                self._api_url("/views"),
                json=view_payload,
                timeout=30,
            )

            if r.status_code in (200, 201):
                view_id = r.json().get("id", "unknown")
                print(f"✅ Дашборд создан! ID: {view_id}")
                return view_id

            if r.status_code == 400:
                print(f"❌ Ошибка валидации: {r.text[:500]}")
            elif r.status_code == 403:
                print("❌ Нет прав доступа. Проверьте разрешения пользователя.")
            else:
                print(f"❌ HTTP {r.status_code}: {r.text[:500]}")

        except requests.exceptions.RequestException as e:
            print(f"❌ Ошибка запроса: {e}")
            return ""

        return ""

    def _build_view_state(self, dashboard: dict[str, Any]) -> dict[str, Any]:
        """Построение состояния view для дашборда."""
        widgets = []

        for w in dashboard["widgets"]:
            widget = self._create_widget(w)
            if widget:
                widgets.append(widget)

        return {
            "selected_fields": None,
            "static_message_list": None,
            "widgets": widgets,
            "titles": {w["id"]: w["title"] for w in dashboard["widgets"]},
            "widget_mapping": {},
            "positions": [
                {
                    "col": w["position"]["x"],
                    "row": w["position"]["y"],
                    "width": w["position"]["width"],
                    "height": w["position"]["height"],
                    "widget_id": w["id"],
                }
                for w in dashboard["widgets"]
            ],
            "formatting": {
                "highlights": [],
            },
            "display_mode_settings": {
                "positions": {},
            },
        }

    def _create_widget(self, widget_config: dict[str, Any]) -> dict[str, Any] | None:
        """Создание конфигурации виджета."""
        w_type = widget_config["type"]
        cfg = widget_config["config"]

        # Определяем тип виджета для Graylog
        if w_type == "value_list":
            return self._create_value_widget(widget_config, cfg)
        if w_type == "bar_chart":
            return self._create_chart_widget(widget_config, cfg)
        if w_type == "data_table":
            return self._create_table_widget(widget_config, cfg)
        print(f"⚠️ Неизвестный тип виджета: {w_type}")
        return None

    def _create_value_widget(self, config: dict, cfg: dict) -> dict:
        """Виджет со списком значений (aggregation)."""
        return {
            "id": config["id"],
            "type": "AGGREGATION",
            "filter": config.get("query", "*"),
            "streams": [config.get("stream_id", "")],
            "timerange": {
                "type": "relative",
                "range": 3600,  # 1 hour
            },
            "query": {
                "type": "elasticsearch",
                "query_string": config.get("query", "*"),
            },
            "config": {
                "row_pivots": [
                    {
                        "field": cfg["group_by"],
                        "type": "values",
                        "config": {"limit": cfg.get("limit", 10)},
                    },
                ],
                "column_pivots": [],
                "series": [{"config": {}, "function": cfg.get("metric", "count()")}],
                "sort": [{"direction": cfg.get("sort", "DESC"), "field": cfg.get("metric", "count()")}],
                "visualization": "table",
                "rollup": False,
            },
        }

    def _create_chart_widget(self, config: dict, cfg: dict) -> dict:
        """Виджет с бар-чартом."""
        return {
            "id": config["id"],
            "type": "AGGREGATION",
            "filter": config.get("query", "*"),
            "streams": [config.get("stream_id", "")],
            "timerange": {
                "type": "relative",
                "range": 3600,
            },
            "query": {
                "type": "elasticsearch",
                "query_string": config.get("query", "*"),
            },
            "config": {
                "row_pivots": [
                    {
                        "field": cfg["group_by"],
                        "type": "values",
                        "config": {"limit": cfg.get("limit", 10)},
                    },
                ],
                "column_pivots": [],
                "series": [{"config": {}, "function": cfg.get("metric", "count()")}],
                "sort": [{"direction": cfg.get("sort", "DESC"), "field": cfg.get("metric", "count()")}],
                "visualization": "bar",
                "rollup": False,
            },
        }

    def _create_table_widget(self, config: dict, cfg: dict) -> dict:
        """Виджет с таблицей данных."""
        return {
            "id": config["id"],
            "type": "messages",
            "filter": config.get("query", "*"),
            "streams": [config.get("stream_id", "")],
            "timerange": {
                "type": "relative",
                "range": 3600,
            },
            "query": {
                "type": "elasticsearch",
                "query_string": config.get("query", "*"),
            },
            "config": {
                "fields": cfg.get("columns", ["timestamp", "message"]),
                "show_message_row": True,
                "sort": [{"direction": "DESC", "field": "timestamp"}],
            },
        }

    def create_saved_searches(self, config: dict[str, Any]) -> list[str]:
        """Создание сохранённых поисков."""
        searches = config["dashboard"].get("saved_searches", [])
        created = []

        for s in searches:
            print(f"  🔍 Создание saved search: {s['title']}")
            try:
                payload = {
                    "title": s["title"],
                    "query": s["query"],
                    "description": s.get("description", ""),
                    "streams": [config["dashboard"]["stream_id"]],
                }

                r = self.session.post(
                    self._api_url("/search/saved"),
                    json=payload,
                    timeout=15,
                )

                if r.status_code in (200, 201):
                    search_id = r.json().get("id", "unknown")
                    print(f"  ✅ Создан: {search_id}")
                    created.append(search_id)
                else:
                    print(f"  ⚠️ HTTP {r.status_code}: {r.text[:200]}")

            except Exception as e:
                print(f"  ❌ Ошибка: {e}")

        return created


def main():
    parser = argparse.ArgumentParser(description="Создание дашборда Graylog")
    parser.add_argument(
        "--config",
        default="docs/graylog_dashboard_config.json",
        help="Путь к конфигурационному файлу дашборда",
    )
    parser.add_argument("--skip-test", action="store_true", help="Пропустить проверку подключения")

    args = parser.parse_args()

    # Загрузка конфигурации
    try:
        creator = GraylogDashboardCreator(
            require_env("GRAYLOG_URL"),
            require_env("GRAYLOG_USERNAME"),
            require_env("GRAYLOG_PASSWORD"),
        )
        config = creator.load_config(args.config)
    except FileNotFoundError as e:
        print(f"❌ {e}")
        sys.exit(1)
    except RuntimeError as e:
        print(f"❌ {e}")
        sys.exit(1)

    # Проверка подключения
    if not args.skip_test:
        print("🔌 Проверка подключения к Graylog REST API...")
        if not creator.test_connection():
            print("\n💡 Убедитесь, что:")
            print("   1. Вы находитесь в той же сети, что и Graylog")
            print("   2. REST API доступен (не только MCP)")
            print("   3. У пользователя есть права доступа к API")
            sys.exit(1)

    # Создание дашборда
    view_id = creator.create_dashboard(config)
    if not view_id:
        print("\n❌ Не удалось создать дашборд")
        sys.exit(1)

    # Создание saved searches
    print("\n🔍 Создание сохранённых поисков...")
    searches = creator.create_saved_searches(config)

    # Итог
    print("\n" + "=" * 60)
    print("✅ Дашборд успешно создан!")
    print(f"   ID: {view_id}")
    print(f"   URL: {creator.base_url}/dashboards/{view_id}")
    print(f"   Saved searches: {len(searches)}")
    print("=" * 60)


if __name__ == "__main__":
    main()
