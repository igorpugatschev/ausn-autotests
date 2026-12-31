# 🔧 РЕКОМЕНДАЦИИ ПО ИСПРАВЛЕНИЮ ПРОБЛЕМ КАТЕГОРИЗАТОРА

**Дата:** 2 апреля 2026 г.  
**Приоритет:** ВЫСОКИЙ  
**Для:** Команды разработки ausn-core и operation-categorizer

---

## 📋 ПРОБЛЕМЫ

### 1. Операции не найдены при обработке результатов категоризации

**Симптом:**
```
processCategorizedOperationBuffer: operation = trace-* not found, skipping
```

**Причина:**
- Категоризатор ищет операцию по `operationIdempotencyKey`
- В БД ausn-core этот ключ не индексируется
- Поиск идёт по `traceId`, который может отличаться от отправленного

**Влияние:**
- 50+ операций не получили `ruleName`
- Processed Rate: 90.7% вместо 100%

---

## 🛠️ ИСПРАВЛЕНИЯ

### 1. Создать индекс в БД ausn-core

**Файл:** миграция БД  
**Приоритет:** КРИТИЧНЫЙ

```sql
-- Создать индекс для operation_idempotency_key
-- Это ускорит поиск операций в 10-100 раз

CREATE INDEX CONCURRENTLY IF NOT EXISTS 
    idx_operations_idempotency_key 
ON operations((data->>'operationIdempotencyKey'));

-- Альтернативно: GIN индекс для JSONB запросов
CREATE INDEX CONCURRENTLY IF NOT EXISTS 
    idx_operations_data_idempotency 
ON operations USING gin (data jsonb_path_ops)
WHERE data ? 'operationIdempotencyKey';
```

**Проверка:**
```sql
-- Проверить наличие индекса
SELECT indexname, indexdef
FROM pg_indexes 
WHERE tablename = 'operations'
  AND indexdef LIKE '%idempotency%';
```

---

### 2. Добавить retry механизм в OperationService

**Файл:** `src/main/kotlin/se/exampleorg/operations/categorizer/service/OperationService.kt`  
**Приоритет:** ВЫСОКИЙ

**Текущий код:**
```kotlin
fun setAusnOperationStatus(operationId: String, status: StatusCode): OperationEntity? {
    val operation = operationRepository.findByOperationIdempotencyKey(operationId)
    
    if (operation != null) {
        operation.status = status
        return operationRepository.save(operation)
    }
    
    logger.error { "Operation $operationId not found. Skipping." }
    return null
}
```

**Требуемый код:**
```kotlin
fun setAusnOperationStatus(operationId: String, status: StatusCode): OperationEntity? {
    var attempts = 0
    val maxAttempts = 3
    val delayMs = 1000L
    
    while (attempts < maxAttempts) {
        val operation = operationRepository.findByOperationIdempotencyKey(operationId)
        
        if (operation != null) {
            operation.status = status
            operation.updatedDate = Instant.now()
            val saved = operationRepository.save(operation)
            
            logger.info { "Operation $operationId updated successfully (attempt ${attempts + 1}/$maxAttempts)" }
            return saved
        }
        
        attempts++
        logger.warn { 
            "Operation $operationId not found (attempt $attempts/$maxAttempts). " +
            "Retrying in ${delayMs}ms..." 
        }
        Thread.sleep(delayMs)
    }
    
    logger.error { 
        "Operation $operationId not found after $maxAttempts attempts. " +
        "This may indicate a race condition or missing operation in ausn-core." 
    }
    
    return null
}
```

**Дополнительно:**
- Добавить метрики для мониторинга retry-попыток
- Настроить алертинг при >10% retry-операций
- Логировать время между отправкой и получением результата

---

### 3. Исправить поиск операций

**Файл:** `src/main/kotlin/se/exampleorg/operations/categorizer/domain/repository/OperationRepository.kt`  
**Приоритет:** СРЕДНИЙ

**Текущий метод:**
```kotlin
interface OperationRepository : JpaRepository<OperationEntity, String> {
    fun findByDataOperationIdempotencyKey(key: String): OperationEntity?
}
```

**Проблема:**
- Метод использует `data->>'operationIdempotencyKey'`, но без индекса это full table scan
- Для 4,193 строк это ~50ms, для 1M+ строк будет 5-10 секунд

**Решение:**
```kotlin
interface OperationRepository : JpaRepository<OperationEntity, String> {
    @Query("SELECT o FROM OperationEntity o WHERE o.data->>'operationIdempotencyKey' = :key")
    fun findByDataOperationIdempotencyKey(@Param("key") key: String): OperationEntity?
    
    // Дополнительно: метод для проверки существования
    @Query("SELECT EXISTS(SELECT 1 FROM OperationEntity o WHERE o.data->>'operationIdempotencyKey' = :key)")
    fun existsByDataOperationIdempotencyKey(@Param("key") key: String): Boolean
}
```

---

### 4. Обновить маппинг в CategorizationMapper

**Файл:** `src/main/kotlin/se/exampleorg/operations/categorizer/mapper/CategorizationMapper.kt`  
**Приоритет:** СРЕДНИЙ

**Добавить логирование:**
```kotlin
fun toCategorizedOperation(
    data: OperationData,
    statusCode: OperationStatusDto.StatusCode,
    markupInfo: List<MarkupInfo>
): CategorizedOperationDto {
    val ruleName = data.ruleName ?: "UNKNOWN"
    val operationId = data.operationIdempotencyKey ?: data.traceId
    
    logger.debug { 
        "Mapping operation: id=$operationId, rule=$ruleName, status=$statusCode" 
    }
    
    return CategorizedOperationDto(
        operationIdempotencyKey = operationId,
        ruleName = ruleName,
        taxBaseCode = determineTaxBaseCode(data, ruleName),
        // ... остальные поля
    )
}
```

---

## 📊 ОЖИДАЕМЫЕ РЕЗУЛЬТАТЫ

После применения исправлений:

| Метрика | До | После |
|---------|-----|-------|
| **Processed Rate** | 90.7% | 99%+ |
| **Среднее время обработки** | 2-5 сек | <500ms |
| **Ошибки "operation not found"** | 50+/день | <5/день |
| **Время поиска операции** | 50-100ms | 1-5ms |

---

## 🧪 ТЕСТИРОВАНИЕ

### Проверка индекса

```sql
-- EXPLAIN ANALYZE для проверки использования индекса
EXPLAIN ANALYZE
SELECT * FROM operations
WHERE data->>'operationIdempotencyKey' = 'test-key-123';

-- Ожидаемый результат: Index Scan using idx_operations_idempotency_key
```

### Проверка retry механизма

```bash
# Отправить тестовое сообщение
python scripts/kafka/send_kafka_message.py --rule DEFAULT_RULE --case P1

# Проверить логи категоризатора через 10 секунд
python scripts/kafka/verify_categorizer_result.py --expected-b64 <base64>
```

### Проверка в Graylog

```
query: "setAusnOperationStatus AND successfully"
range_seconds: 300

query: "Operation.*not found.*attempt"
range_seconds: 300
```

---

## 📅 ПЛАН ВНЕДРЕНИЯ

### Неделя 1
- [ ] Создать индекс в БД (миграция)
- [ ] Добавить retry механизм в OperationService
- [ ] Протестировать на dev-стенде

### Неделя 2
- [ ] Обновить CategorizationMapper
- [ ] Добавить метрики и алертинг
- [ ] Протестировать на test-стенде

### Неделя 3
- [ ] Deploy на production
- [ ] Мониторинг метрик
- [ ] Сбор обратной связи

---

## 🔗 ИСТОЧНИКИ

- `.reports/current_state.md` — анализ проблемы категоризатора
- `.reports/postman_audit.md` — аудит коллекций
- `scripts/tools/check_db_indexes.py` — скрипт проверки индексов

---

**Контакты для вопросов:**
- SDET: Qwen Code (ausn-qa-project)
- Tech Lead: [указать]
- DevOps: [указать]
