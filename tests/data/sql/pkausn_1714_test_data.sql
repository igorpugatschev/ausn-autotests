-- =============================================================================
-- PKAUSN-1714: Тестовые данные для проверки исключения массовой отправки
-- GRANTED_PERMISSIONS_GET после сверки реестра ФНС
-- =============================================================================
-- Данные создаются для TaxpayersOnDboService + TaxpayerRegistry
-- После сверки: профиль должен обновиться до AUSN_CLIENT,
-- НО НЕ должен создаться GRANTED_PERMISSIONS_GET из-за сверки
-- =============================================================================

-- Тестовый ИП (ФЛ) - 12-значный ИНН
-- Тестовый ЮЛ - 10-значный ИНН

-- -----------------------------------------------------------------------------
-- 1. taxpayers_on_dbo (входные данные для TaxpayersOnDboService)
-- -----------------------------------------------------------------------------
INSERT INTO taxpayers_on_dbo (inn, created_date, updated_date)
VALUES
  ('900000000212', NOW(), NOW()),
  ('9000000002', NOW(), NOW())
ON CONFLICT (inn) DO UPDATE SET
  updated_date = NOW();

-- -----------------------------------------------------------------------------
-- 2. taxpayer_registry (реестр ФНС с открытым периодом = IS_IN_AUSN)
-- -----------------------------------------------------------------------------
INSERT INTO taxpayer_registry (inn, raw_periods, periods, created_date, updated_date, status)
VALUES
  ('900000000212', '01.01.2026-', '{"periods":[{"actualEndDate": null, "actualStartDate": [2026, 1, 1]}]}', NOW(), NOW(), 'NOT_SENT'),
  ('9000000002', '01.01.2026-', '{"periods":[{"actualEndDate": null, "actualStartDate": [2026, 1, 1]}]}', NOW(), NOW(), 'NOT_SENT')
ON CONFLICT (inn) DO UPDATE SET
  raw_periods = EXCLUDED.raw_periods,
  periods = EXCLUDED.periods,
  updated_date = NOW(),
  status = 'NOT_SENT';

-- -----------------------------------------------------------------------------
-- 3. profiles (должен быть IS_NOT_AUSN_CLIENT до сверки)
-- -----------------------------------------------------------------------------
INSERT INTO profiles (
  inn, permission, created_date, updated_date, registration_status,
  bind_partner_status, bind_partner_date
)
VALUES
  (
    '900000000212',
    'DEFAULT',
    NOW(),
    NOW(),
    'IS_NOT_AUSN_CLIENT',
    'NOT_BIND',
    NULL
  ),
  (
    '9000000002',
    'DEFAULT',
    NOW(),
    NOW(),
    'IS_NOT_AUSN_CLIENT',
    'NOT_BIND',
    NULL
  )
ON CONFLICT (inn) DO UPDATE SET
  permission = 'DEFAULT',
  registration_status = 'IS_NOT_AUSN_CLIENT',
  bind_partner_status = 'NOT_BIND',
  updated_date = NOW();

-- -----------------------------------------------------------------------------
-- Проверка: считаем GRANTED_PERMISSIONS_GET до сверки
-- -----------------------------------------------------------------------------
-- SELECT 'До сверки:' as stage;
-- SELECT COUNT(*) as granted_perm_count FROM message_requests WHERE type = 'GRANTED_PERMISSIONS_GET';