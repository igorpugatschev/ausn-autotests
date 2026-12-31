# Отчёт о доступности репозиториев ПК АУСН

Дата проверки: 2026-04-22

## Резюме

| Статус | Количество |
|--------|------------|
| ✅ Есть ветка develop | 20 |
| ❌ Нет ветки develop (main) | 5 |
| ⚠️ Нет ветки develop (другая) | 1 |

---

## Проекты с веткой develop

| № | Проект | URL | Основная ветка |
|---|--------|-----|----------------|
| 1 | ausn-frontend-realistbank | example-org/projects/ausn/frontend/apps/ausn-frontend-realistbank | develop |
| 2 | ausn-frontend-ingobank | example-org/projects/ausn/frontend/apps/ausn-frontend-ingobank | develop |
| 3 | ausn-frontend-expobank | example-org/projects/ausn/frontend/apps/ausn-frontend-expobank | develop |
| 4 | ausn-admin-dashboard | example-org/projects/ausn/frontend/ausn-admin-dashboard | develop |
| 5 | ausn-dbo-integration | example-org/projects/ausn/backend/ausn-dbo-integration | develop |
| 6 | ausn-frontend-norvikbank | example-org/projects/ausn/frontend/apps/ausn-frontend-norvikbank | develop |
| 7 | ausn-frontend-maritimebank | example-org/projects/ausn/frontend/apps/ausn-frontend-maritimebank | develop |
| 8 | ausn-frontend-kuzbank | example-org/projects/ausn/frontend/apps/ausn-frontend-kuzbank | develop |
| 9 | ausn-frontend-tkb | example-org/projects/ausn/frontend/apps/ausn-frontend-tkb | develop |
| 10 | ausn-frontend-ubrir | example-org/projects/ausn/frontend/apps/ausn-frontend-ubrir | develop |
| 11 | ausn-frontend-prio-vtb | example-org/projects/ausn/frontend/apps/ausn-frontend-prio-vtb | develop |
| 12 | ausn-frontend-uralsib | example-org/projects/ausn/frontend/apps/ausn-frontend-uralsib | develop |
| 13 | ausn-frontend-hlynov | example-org/projects/ausn/frontend/apps/ausn-frontend-hlynov | develop |
| 14 | ausn-admin-backend | example-org/projects/ausn/backend/ausn-admin-backend | develop |
| 15 | ausn-qa-project | example-org/projects/ausn/integrator/ausn-qa-project | develop |
| 16 | ausn-front-gateway-gpb | example-org/projects/ausn/integrator/front-module/ausn-front-gateway-gpb | develop |
| 17 | ausn-demo-backend-emulator | example-org/projects/ausn/integrator/front-module/ausn-demo-backend-emulator | develop |
| 18 | dbo-emulator | example-org/projects/ausn/integrator/front-module/dbo-emulator | develop |
| 19 | ausn-front-module | example-org/projects/ausn/integrator/front-module/ausn-front-module | develop |
| 20 | dss-service | example-org/projects/ausn/integrator/dss-service | develop |

---

## Проекты БЕЗ ветки develop

### Используют main (не develop)

| № | Проект | URL | Основная ветка |
|---|--------|-----|----------------|
| 1 | ausn-api | example-org/projects/ausn/ausn-api | main |
| 2 | ausn-ai | example-org/projects/ausn/ausn-ai | main |
| 3 | frontend-dbo-emulator | example-org/projects/ausn/frontend/frontend-dbo-emulator | main |
| 4 | local-dev-env | example-org/projects/ausn/local-dev-env | main |
| 5 | ci-cd-components | example-org/projects/ausn/integrator/ci-cd-components | main |

### Другие случаи

| № | Проект | URL | Основная ветка | Примечание |
|---|--------|-----|----------------|------------|
| 1 | ftps-to-tg-bot | example-org/projects/ausn/testing/ftps-to-tg-bot | master | Нестандартная ветка |

---

## Рекомендации

### Для тестирования и разработки

Для следующих проектов **рекомендуется создать ветку develop** для единообразия:

1. **ausn-api** (id: 80650334) — API-сервис
2. **ausn-ai** (id: 80407258) — AI/ML сервис
3. **frontend-dbo-emulator** (id: 79522201) — эмулятор
4. **local-dev-env** (id: 77267652) — локальное окружение
5. **ci-cd-components** (id: 77193680) — CI/CD компоненты

### Или использовать main

Альтернативно, можно принять `main` как основную ветку для этих проектов и использовать её для тестирования.

---

## Доступ к репозиториям

Все репозитории доступны по адресу: **gitlab.com/example-org/projects/ausn/**

### Примеры URL

```
# ausn-api
https://gitlab.com/example-org/projects/ausn/ausn-api

# ausn-admin-backend
https://gitlab.com/example-org/projects/ausn/backend/ausn-admin-backend

# ausn-frontend-*
https://gitlab.com/example-org/projects/ausn/frontend/apps/ausn-frontend-*

# ausn-qa-project (этот проект)
https://gitlab.com/example-org/projects/ausn/integrator/ausn-qa-project
```

### SSH доступ

```bash
git@gitlab.com:example-org/projects/ausn/ausn-api.git
git@gitlab.com:example-org/projects/ausn/backend/ausn-admin-backend.git
git@gitlab.com:example-org/projects/ausn/ausn-ai.git
# и т.д.
```

---

## Вывод

- **80% проектов** (20 из 26) уже используют `develop` как основную ветку
- **20% проектов** (5 из 26) используют `main`
- Для консистентности рекомендуется либо:
  - Создать ветку `develop` в проектах с `main`
  - Или принять `main` как стандарт для backend-сервисов (ausn-api, ausn-ai)