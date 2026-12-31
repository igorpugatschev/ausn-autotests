"""Generate manual Postman collections from pytest API scenarios."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "postman" / "collections" / "manual-regression"
CHECKLIST_OUT = ROOT / "postman" / "collections" / "manual-checklists"
UNRESOLVED_RE = re.compile(r"<[^>]+>")
SOURCE_DIRS = [ROOT / "tests" / "api", ROOT / "tests" / "tooling", ROOT / "tests" / "kafka"]
METHODS = {"get", "post", "put", "delete", "patch"}
STATUS_RE = re.compile(r"status_code\s*(?:==|in)\s*(\([^)]*\)|\d+)")
VAR_MAP = {
    "BASE_URL": "base_url",
    "BIND_PARTNER_URL": "base_url",
    "FORCE_GRANTED_PERMISSIONS_URL": "base_url",
    "INN_IP": "inn_ip",
    "auth_token_ip": "auth_token",
    "auth_token_ul": "auth_token_registered_ul",
    "auth_token_unregistered_ip": "auth_token_unregistered",
    "auth_token_registered_ip": "auth_token_registered_ip",
    "auth_token_registered_ul": "auth_token_registered_ul",
    "auth_token_bound_bank_client": "auth_token_bound_bank_client",
    "auth_token_ex_bank_client": "auth_token_ex_bank_client",
    "inn_ip": "inn_ip",
    "inn_ul": "inn_ul",
    "inn_unregistered_ip": "inn_unregistered_ip",
    "inn_registered_ip": "inn_registered_ip",
    "inn_registered_ul": "inn_registered_ul",
    "inn_bound_bank_client": "inn_bound_bank_client",
    "inn_ex_bank_client": "inn_ex_bank_client",
    "begin_date": "begin_date",
    "end_date": "end_date",
    "manual_unbind_ausn_client_inn": "manual_unbind_ausn_client_inn",
    "manual_unbind_not_ausn_client_inn": "manual_unbind_not_ausn_client_inn",
}
ENV_PREFIXES = ("auth_token", "inn_", "begin_", "end_", "kafka_topic", "admin_url", "base_url", "redpanda_url")
FUNCTIONAL_COLLECTION_STEMS = {
    "test_message_requests_response": "message_requests_response",
    "test_profile_status_consistency": "profile_status_consistency",
    "test_role_permissions": "role_permissions",
}


def collection_stem(path: Path) -> str:
    return FUNCTIONAL_COLLECTION_STEMS.get(path.stem, path.stem.removeprefix("test_"))


def postman_var(name: str) -> str:
    return "{{" + VAR_MAP.get(name, name) + "}}"


def placeholder(expr: str) -> str:
    return "<" + expr.replace("\n", " ") + ">"


def is_env_candidate(name: str) -> bool:
    return name in VAR_MAP or name.startswith(ENV_PREFIXES)


def ast_value(node: ast.AST | None, variables: dict[str, Any]) -> Any:  # noqa: PLR0911, PLR0912
    if node is None:
        return None
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in variables:
            return variables[node.id]
        return postman_var(node.id) if is_env_candidate(node.id) else placeholder(node.id)
    if isinstance(node, ast.Attribute):
        expr = ast.unparse(node)
        if expr in variables:
            return variables[expr]
        if node.attr in variables:
            return variables[node.attr]
        return placeholder(expr)
    if isinstance(node, ast.Dict):
        return {
            str(ast_value(k, variables)): ast_value(v, variables)
            for k, v in zip(node.keys, node.values, strict=False)
            if k is not None
        }
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        return [ast_value(v, variables) for v in node.elts]
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for item in node.values:
            if isinstance(item, ast.Constant):
                parts.append(str(item.value))
            elif isinstance(item, ast.FormattedValue):
                expr = ast.unparse(item.value)
                if isinstance(item.value, ast.Name) and item.value.id in variables:
                    parts.append(str(variables[item.value.id]))
                elif expr in variables:
                    parts.append(str(variables[expr]))
                elif isinstance(item.value, ast.Attribute) and item.value.attr in variables:
                    parts.append(str(variables[item.value.attr]))
                else:
                    parts.append(placeholder(expr))
        return "".join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return str(ast_value(node.left, variables)) + str(ast_value(node.right, variables))
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id == "dict" and node.args:
            value = ast_value(node.args[0], variables)
            return dict(value) if isinstance(value, dict) else value
        if isinstance(node.func, ast.Name) and node.func.id == "_now_iso":
            return "{{$isoTimestamp}}"
        if isinstance(node.func, ast.Attribute) and node.func.attr == "copy":
            value = ast_value(node.func.value, variables)
            return dict(value) if isinstance(value, dict) else value
        if isinstance(node.func, ast.Attribute) and node.func.attr == "generate_date_range":
            return [postman_var("begin_date"), postman_var("end_date")]
        return placeholder(ast.unparse(node))
    try:
        return ast.literal_eval(node)
    except Exception:
        return placeholder(ast.unparse(node))


def assign_target_name(target: ast.AST) -> str | None:
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, ast.Attribute):
        return target.attr
    return None


def collect_assignments_from_nodes(nodes: list[ast.stmt], initial: dict[str, Any] | None = None) -> dict[str, Any]:
    variables: dict[str, Any] = dict(initial or {})
    for node in nodes:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, (ast.Tuple, ast.List)):
                value = ast_value(node.value, variables)
                if isinstance(value, list):
                    for elt, item in zip(target.elts, value, strict=False):
                        name = assign_target_name(elt)
                        if name:
                            variables[name] = item
                continue
            name = assign_target_name(target)
            if name:
                value = ast_value(node.value, variables)
                variables[name] = value
                if isinstance(target, ast.Attribute):
                    variables[ast.unparse(target)] = value
        elif isinstance(node, ast.AnnAssign):
            name = assign_target_name(node.target)
            if name:
                value = ast_value(node.value, variables)
                variables[name] = value
                if isinstance(node.target, ast.Attribute):
                    variables[ast.unparse(node.target)] = value
    return variables


def collect_module_assignments(tree: ast.Module) -> dict[str, Any]:
    return collect_assignments_from_nodes([n for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign))])


def collect_assignments(fn: ast.FunctionDef, initial: dict[str, Any] | None = None) -> dict[str, Any]:
    variables: dict[str, Any] = dict(initial or {})
    for node in ast.walk(fn):
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, (ast.Tuple, ast.List)):
                value = ast_value(node.value, variables)
                if isinstance(value, list):
                    for elt, item in zip(target.elts, value, strict=False):
                        name = assign_target_name(elt)
                        if name:
                            variables[name] = item
                continue
            name = assign_target_name(target)
            if name:
                value = ast_value(node.value, variables)
                variables[name] = value
                if isinstance(target, ast.Attribute):
                    variables[ast.unparse(target)] = value
        elif isinstance(node, ast.AnnAssign):
            name = assign_target_name(node.target)
            if name:
                value = ast_value(node.value, variables)
                variables[name] = value
                if isinstance(node.target, ast.Attribute):
                    variables[ast.unparse(node.target)] = value
    return variables


def find_http_request(fn: ast.FunctionDef, variables: dict[str, Any]) -> dict[str, Any] | None:
    for node in ast.walk(fn):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        method = node.func.attr.lower()
        if method not in METHODS:
            continue
        target = ast.unparse(node.func.value)
        if not any(token in target for token in ("http_client", "client", "admin_client")):
            continue
        kwargs = {kw.arg: kw.value for kw in node.keywords if kw.arg}
        url_node = kwargs.get("url") or (node.args[0] if node.args else None)
        if not url_node:
            continue
        return {
            "method": method.upper(),
            "url": ast_value(url_node, variables),
            "params": ast_value(kwargs.get("params"), variables),
            "body": ast_value(kwargs.get("json"), variables),
            "headers": ast_value(kwargs.get("headers"), variables),
        }
    return None


def find_kafka_action(fn: ast.FunctionDef, variables: dict[str, Any]) -> dict[str, Any] | None:
    for node in ast.walk(fn):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        attr = node.func.attr
        if attr not in {"send_operation", "send_and_verify", "read_messages", "health_check"}:
            continue
        kwargs = {kw.arg: kw.value for kw in node.keywords if kw.arg}
        message = ast_value(node.args[0], variables) if node.args else ast_value(kwargs.get("message"), variables)
        topic = ast_value(kwargs.get("topic"), variables) or "{{kafka_topic_operation_in}}"
        return {"action": attr, "message": message, "topic": topic}
    return None


def expected_statuses(fn: ast.FunctionDef) -> list[int]:
    source = ast.unparse(fn)
    statuses: set[int] = set()
    for m in STATUS_RE.finditer(source):
        for n in re.findall(r"\d{3}", m.group(1)):
            statuses.add(int(n))
    if "_skip_if_not_deployed" in source:
        statuses.add(404)
    return sorted(statuses) or [200]


def expected_assertions(fn: ast.FunctionDef) -> list[str]:
    items = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Assert):
            value = ast.unparse(node.test)
            if len(value) <= 220:
                items.append(value)
    return items[:20]


def base_var(path: Path) -> str:
    stem = path.stem
    if "admin" in stem:
        return "admin_url"
    if "kafka" in path.parts or "categorizer" in path.parts:
        return "redpanda_url"
    return "base_url"


def build_url(path: Path, raw_path: Any, params: Any) -> str:
    raw_path = str(raw_path or "/")
    raw = raw_path if raw_path.startswith(("http", "{{")) else "{{" + base_var(path) + "}}" + raw_path
    query = []
    if isinstance(params, dict):
        for key, value in params.items():
            query.append({"key": str(key), "value": str(value)})
    if query:
        raw += ("&" if "?" in raw else "?") + "&".join(f"{q['key']}={q['value']}" for q in query)
    return raw


def common_tests(statuses: list[int], manual: bool) -> list[str]:
    lines = ["// Автопроверки ожидаемых результатов, сгенерированные из pytest."]
    if manual:
        lines += [
            "pm.test('Сценарий содержит тестовые данные', function () { pm.expect(pm.request.body.raw).to.be.a('string').and.not.empty; });",
            "pm.test('Сценарий содержит ожидаемые assertions', function () { const data = JSON.parse(pm.request.body.raw); pm.expect(data.expected_assertions).to.be.an('array'); });",
        ]
    else:
        lines += [
            f"const expectedStatuses = [{', '.join(map(str, statuses))}];",
            "pm.test('HTTP статус входит в ожидаемый набор', function () { pm.expect(expectedStatuses).to.include(pm.response.code); });",
            "pm.test('Время ответа меньше 5000 мс', function () { pm.expect(pm.response.responseTime).to.be.below(5000); });",
            "const ct = pm.response.headers.get('Content-Type') || '';",
            "if (ct.includes('application/json') && pm.response.text()) pm.test('Ответ является валидным JSON', function () { pm.response.json(); });",
            "if (pm.response.code >= 400 && ct.includes('application/json') && pm.response.text()) { const body = pm.response.json(); pm.test('Ошибка содержит диагностическое сообщение', function () { pm.expect(JSON.stringify(body)).to.match(/message|error|errors|detail|title/i); }); }",
        ]
    return lines


def prerequest_script() -> list[str]:
    return [
        "pm.request.headers.upsert({ key: 'Accept', value: 'application/json' });",
        "pm.request.headers.upsert({ key: 'Content-Type', value: 'application/json' });",
        "const rawUrl = pm.request.url.toString();",
        "const adminUrl = pm.environment.get('admin_url') || '';",
        "const requestName = (pm.info.requestName || '').toLowerCase();",
        "const skipAnyAuth = requestName.includes('no auth');",
        "const skipAdminAuth = skipAnyAuth || requestName.includes('invalid token');",
        "function applyAdminToken(token) { pm.request.headers.upsert({ key: 'Authorization', value: token }); }",
        "if (adminUrl && rawUrl.startsWith(adminUrl) && !skipAdminAuth) {",
        "  const cachedToken = pm.environment.get('admin_auth_token');",
        "  const expiresAt = Number(pm.environment.get('admin_auth_expires_at') || 0);",
        "  if (cachedToken && Date.now() < expiresAt) { applyAdminToken(cachedToken); }",
        "  else {",
        "    const authUrl = pm.environment.get('admin_auth_url');",
        "    const authProvider = pm.environment.get('admin_auth_provider');",
        "    const useAdminLogin = authProvider || (authUrl && authUrl.endsWith('/auth/login'));",
        "    const authRequest = useAdminLogin ? {",
        "      url: authUrl,",
        "      method: 'POST',",
        "      header: { 'Content-Type': 'application/json' },",
        "      body: { mode: 'raw', raw: JSON.stringify(Object.assign({",
        "        login: pm.environment.get('admin_auth_username'),",
        "        password: pm.environment.get('admin_auth_password')",
        "      }, authProvider ? { provider: authProvider } : {})) }",
        "    } : {",
        "      url: authUrl,",
        "      method: 'POST',",
        "      header: { 'Content-Type': 'application/x-www-form-urlencoded' },",
        "      body: { mode: 'urlencoded', urlencoded: [",
        "        { key: 'grant_type', value: 'password' },",
        "        { key: 'client_id', value: pm.environment.get('admin_auth_client_id') },",
        "        { key: 'client_secret', value: pm.environment.get('admin_auth_client_secret') },",
        "        { key: 'username', value: pm.environment.get('admin_auth_username') },",
        "        { key: 'password', value: pm.environment.get('admin_auth_password') }",
        "      ] }",
        "    };",
        "    pm.sendRequest(authRequest, function (err, res) {",
        "      if (err || !res || res.code !== 200) { throw new Error('Admin auth failed: ' + (err || (res && res.text()))); }",
        "      const body = res.json();",
        "      const rawToken = body.accessToken || body.access_token;",
        "      if (!rawToken) { throw new Error('Admin auth response does not contain accessToken'); }",
        "      const token = rawToken.startsWith('Bearer ') ? rawToken : 'Bearer ' + rawToken;",
        "      pm.environment.set('admin_auth_token', token);",
        "      pm.environment.set('admin_auth_expires_at', String(Date.now() + 240000));",
        "      applyAdminToken(token);",
        "    });",
        "  }",
        "} else if (!skipAnyAuth) {",
        "  if (!pm.request.headers.has('Authorization') && pm.environment.get('auth_token')) pm.request.headers.upsert({ key: 'Authorization', value: pm.environment.get('auth_token') });",
        "  if (!pm.request.headers.has('X-Client-Data') && pm.environment.get('auth_token')) pm.request.headers.upsert({ key: 'X-Client-Data', value: pm.environment.get('auth_token') });",
        "}",
    ]


def test_data(
    path: Path,
    cls_name: str | None,
    fn: ast.FunctionDef,
    variables: dict[str, Any],
    req: dict[str, Any] | None,
    kafka: dict[str, Any] | None,
) -> dict[str, Any]:
    fixtures = sorted({arg.arg for arg in fn.args.args if arg.arg != "self"})
    data: dict[str, Any] = {
        "source_file": str(path.relative_to(ROOT)),
        "source_test": f"{cls_name + '.' if cls_name else ''}{fn.name}",
        "fixtures_or_variables": fixtures,
        "expected_statuses": expected_statuses(fn),
        "expected_assertions": expected_assertions(fn),
    }
    interesting = {
        key: value
        for key, value in variables.items()
        if key in {"body", "payload", "params", "headers", "url", "message", "expected_rule"}
        or any(token in key for token in ("inn", "id", "date", "status", "topic", "rule"))
    }
    if req:
        data["http_request"] = req
    if kafka:
        data["kafka_action"] = kafka
    if interesting:
        data["extracted_test_data"] = interesting
    return data


def item_for(
    path: Path,
    cls_name: str | None,
    fn: ast.FunctionDef,
    initial: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], str]:
    variables = collect_assignments(fn, initial)
    req = find_http_request(fn, variables)
    kafka = None if req else find_kafka_action(fn, variables)
    data = test_data(path, cls_name, fn, variables, req, kafka)
    statuses = expected_statuses(fn)
    source = data["source_test"]
    description = (
        f"Источник pytest: `{data['source_file']}` -> `{source}`.\n\n"
        "Коллекция включает тестовые данные, ожидаемые результаты и автопроверки во вкладке Tests."
    )

    if req:
        headers = [{"key": "Accept", "value": "application/json"}, {"key": "Content-Type", "value": "application/json"}]
        hdrs = req.get("headers")
        if isinstance(hdrs, dict):
            for key, value in hdrs.items():
                if str(key).lower() in {"authorization", "x-client-data"}:
                    headers.append({"key": str(key), "value": str(value)})
        elif "no_auth" not in fn.name:
            token_var = "{{admin_auth_token}}" if base_var(path) == "admin_url" else "{{auth_token}}"
            headers += [{"key": "Authorization", "value": token_var}]
            if base_var(path) != "admin_url":
                headers.append({"key": "X-Client-Data", "value": token_var})
        request_url = build_url(path, req["url"], req.get("params"))
        request: dict[str, Any] = {
            "method": req["method"],
            "header": headers,
            "url": request_url,
            "description": description,
        }
        if req.get("body") is not None and req["method"] in {"POST", "PUT", "PATCH", "DELETE"}:
            request["body"] = {
                "mode": "raw",
                "raw": json.dumps(req["body"], ensure_ascii=False, indent=2),
                "options": {"raw": {"language": "json"}},
            }
            request["description"] += (
                "\n\nДополнительные тестовые данные и ожидания:\n```json\n"
                + json.dumps({k: v for k, v in data.items() if k != "http_request"}, ensure_ascii=False, indent=2)
                + "\n```"
            )
        else:
            request["description"] += (
                "\n\nТестовые данные и ожидания:\n```json\n" + json.dumps(data, ensure_ascii=False, indent=2) + "\n```"
            )
        kind = "http"
    elif kafka:
        payload = {"topic": kafka.get("topic"), "message": kafka.get("message") or data}
        request = {
            "method": "POST",
            "header": [{"key": "Content-Type", "value": "application/json"}],
            "url": "{{redpanda_url}}/redpanda.api.console.v1alpha1.ConsoleService/PublishMessage",
            "description": description
            + "\n\nKafka/Redpanda scenario. При необходимости адаптируйте payload к Redpanda Console API.",
            "body": {
                "mode": "raw",
                "raw": json.dumps(payload, ensure_ascii=False, indent=2),
                "options": {"raw": {"language": "json"}},
            },
        }
        kind = "kafka"
    else:
        request = {
            "method": "POST",
            "header": [{"key": "Content-Type", "value": "application/json"}],
            "url": "{{base_url}}/manual-verification",
            "description": description
            + "\n\nManual/DB verification: прямой HTTP/Kafka-запрос не извлечён статически. Используйте Body как чек-лист ручной проверки.",
            "body": {
                "mode": "raw",
                "raw": json.dumps(data, ensure_ascii=False, indent=2),
                "options": {"raw": {"language": "json"}},
            },
        }
        kind = "manual"

    item = {
        "name": fn.name.replace("test_", "").replace("_", " ").capitalize(),
        "event": [
            {"listen": "test", "script": {"type": "text/javascript", "exec": common_tests(statuses, kind == "manual")}},
        ],
        "request": request,
        "response": [],
    }
    return item, kind


def item_raw_url(item: dict[str, Any]) -> str:
    url = item.get("request", {}).get("url")
    if isinstance(url, dict):
        return str(url.get("raw", ""))
    return str(url or "")


def is_runner_safe(item: dict[str, Any], kind: str) -> bool:
    raw = item_raw_url(item)
    return bool(raw) and kind != "manual" and "/manual-verification" not in raw and not UNRESOLVED_RE.search(raw)


def checklist_entry(path: Path, cls_name: str | None, item: dict[str, Any], kind: str, reason: str) -> dict[str, Any]:
    body = item.get("request", {}).get("body", {}).get("raw")
    return {
        "source_file": str(path.relative_to(ROOT)),
        "source_test": f"{cls_name + '.' if cls_name else ''}{item['name']}",
        "kind": kind,
        "reason": reason,
        "url": item_raw_url(item),
        "test_data": json.loads(body) if body else None,
        "description": item.get("request", {}).get("description", ""),
    }


def parse_module(path: Path) -> tuple[dict[str, Any], dict[str, int], list[dict[str, Any]]]:
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    module_vars = collect_module_assignments(tree)
    folders = []
    checklist: list[dict[str, Any]] = []
    stats = {"total": 0, "http": 0, "kafka": 0, "manual": 0, "executable": 0, "checklist": 0}

    def add(fn: ast.FunctionDef, cls_name: str | None, bucket: list[dict[str, Any]], initial: dict[str, Any]) -> None:
        item, kind = item_for(path, cls_name, fn, initial)
        stats["total"] += 1
        stats[kind] += 1
        if is_runner_safe(item, kind):
            stats["executable"] += 1
            bucket.append(item)
        else:
            stats["checklist"] += 1
            reason = "manual_or_db" if kind == "manual" else "unresolved_url_or_non_executable_request"
            checklist.append(checklist_entry(path, cls_name, item, kind, reason))

    module_items = []
    for fn in [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]:
        add(fn, None, module_items, module_vars)
    if module_items:
        folders.append({"name": "Module functions", "item": module_items})

    for cls in [n for n in tree.body if isinstance(n, ast.ClassDef)]:
        tests = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
        if tests:
            class_vars = collect_assignments_from_nodes(
                [n for n in cls.body if isinstance(n, (ast.Assign, ast.AnnAssign))],
                module_vars,
            )
            items = []
            for fn in tests:
                add(fn, cls.name, items, class_vars)
            if items:
                folders.append({"name": cls.name, "item": items})

    collection = {
        "info": {
            "_postman_id": f"manual-{path.stem}",
            "name": f"AUSN Manual Regression - {path.stem.replace('test_', '').replace('_', ' ').upper()}",
            "description": "Полная ручная Postman-коллекция по pytest test-cases: все сценарии, тестовые данные и автопроверки ожидаемых результатов.",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "event": [{"listen": "prerequest", "script": {"type": "text/javascript", "exec": prerequest_script()}}],
        "item": folders,
        "variable": [],
    }
    return collection, stats, checklist


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    CHECKLIST_OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.postman_collection.json"):
        old.unlink()
    for old in CHECKLIST_OUT.glob("*"):
        if old.is_file():
            old.unlink()
    summary = []
    for source_dir in SOURCE_DIRS:
        for path in sorted(source_dir.rglob("test_*.py")):
            if "__pycache__" in path.parts:
                continue
            collection, stats, checklist = parse_module(path)
            if stats["total"] == 0:
                continue
            rel_dir = path.parent.relative_to(ROOT / "tests")
            prefix = "_".join(rel_dir.parts) + "_" if rel_dir.parts else ""
            stem = collection_stem(path)
            out_path = OUT / f"{prefix}{stem}.postman_collection.json"
            checklist_path = CHECKLIST_OUT / f"{prefix}{stem}.manual_checklist.json"
            row = {"file": str(path.relative_to(ROOT)), **stats}
            if collection["item"]:
                out_path.write_text(json.dumps(collection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                row["collection"] = str(out_path.relative_to(ROOT))
            if checklist:
                checklist_path.write_text(json.dumps(checklist, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                row["manual_checklist"] = str(checklist_path.relative_to(ROOT))
            summary.append(row)

    coverage = {
        "total_test_cases": sum(r["total"] for r in summary),
        "http_test_cases": sum(r["http"] for r in summary),
        "kafka_test_cases": sum(r["kafka"] for r in summary),
        "manual_or_db_test_cases": sum(r["manual"] for r in summary),
        "executable_test_cases": sum(r["executable"] for r in summary),
        "checklist_only_test_cases": sum(r["checklist"] for r in summary),
        "collections_count": sum(1 for r in summary if "collection" in r),
        "collections": summary,
    }
    (OUT / "coverage-report.json").write_text(
        json.dumps(coverage, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (OUT / "README.md").write_text(readme(coverage), encoding="utf-8")
    print(json.dumps(coverage, ensure_ascii=False, indent=2))


def readme(coverage: dict[str, Any]) -> str:
    return f"""# AUSN Manual Regression Postman Collections

Полный ручной слой Postman для pytest-сценариев `tests/api`, `tests/tooling` и `tests/kafka`.

## Покрытие

- Всего test-cases: {coverage["total_test_cases"]}
- HTTP test-cases: {coverage["http_test_cases"]}
- Kafka/Redpanda test-cases: {coverage["kafka_test_cases"]}
- Manual/DB verification items: {coverage["manual_or_db_test_cases"]}
- Коллекций: {coverage["collections_count"]}

## Что входит в каждый test-case

- Отдельный Postman request на каждый pytest test-case.
- Тестовые данные: URL, query/body/header values, fixtures/env variables, payload/params/topic/rule data.
- Ожидаемые результаты: HTTP statuses и список pytest assertions.
- Автопроверки: статус, response time, JSON-validity, диагностические поля ошибок; для Manual/DB items - проверка наличия тестовых данных и expected assertions.

## Best practices Postman

Реализовано по рекомендациям Postman API Test Automation: понятные бизнес-названия запросов, realistic example data, проверки happy/error paths, описания business rules, environment variables, запуск через Collection Runner/Postman CLI/Newman.

## Запуск

1. Импортировать `postman/AUSN_Full_Test_Environment.postman_environment.json`.
2. Импортировать `_INDEX.postman_collection.json` или нужную коллекцию из этого каталога.
3. Проверить переменные `base_url`, `admin_url`, `redpanda_url`, `auth_token*`, `inn*`, `begin_date`, `end_date`.
4. Запускать отдельные папки/запросы вручную или через Collection Runner.

## Ограничения

Manual/DB verification items созданы для pytest-сценариев без прямого HTTP/Kafka request. Они включены, чтобы пользователь видел все тест-кейсы, тестовые данные и ожидаемые проверки. Фактическую DB часть нужно выполнять по описанию или через профильный tooling/DB доступ.
"""


if __name__ == "__main__":
    main()
