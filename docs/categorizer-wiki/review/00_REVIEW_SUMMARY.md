# Ревью тест-кейсов categorizer

> Дата: 2026-04-24
> Статус: ✅ Завершено

## Критические баги categorizer

| № | Правило | Проблема | Тестов | Статус |
|---|--------|----------|--------|--------|
| 1 | SIMPLE_OUTGOING | ruleName=None | 8 | Открыт |
| 2 | INCOMING_FROM_BUSINESS_4_1_2 | DEFAULT_RULE | 2 | Открыт |
| 3 | ACQUIRING_INCOMING_4_4_1 | Конфликт с SBP | 4 | Открыт |
| 4 | DEFAULT_RULE | Known issue | 1 | Известен |

## Negative тесты

Многие Negative тесты падают — правило срабатывает на данных, которые НЕ должны его вызывать.

## Статус правил в БД

- 87 активных правил
- 1 отключён (OUTGOING_REFUND)

## Рекомендации

1. Исправить SIMPLE_OUTGOING — ни одно правило не срабатывает
2. Исследовать баг INCOMING_FROM_BUSINESS_4_1_2 (P5, P6)
3. Проверить ACQUIRING — конфликт с SBP