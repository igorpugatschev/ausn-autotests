-- =============================================================================
-- Test Data для Bind Partner Request (PKAUSN-1753)
-- =============================================================================
-- Endpoint: POST /ausn-service/v1/tooling/force-bind-partner-request
--
-- Opisanie:
--   SQL-script dlya podgotovki testovyh dannyh k API-testam privyazki klientov
--   k banku cherez tul. Sozdayot profili s razlichnymi kombinaciyami statusov
--   dlya proverki biznes-logiki filtracii.
--
-- Vazhno:
--   - Script IDEMPOTENT - pered vstavkoy vypolnyaetsya ochistka
--   - Ispolzovat TOLKO v testovom okruzhenii
--   - INN v formate stroki (kavychki obyazatelny)
--
-- =============================================================================

-- =============================================================================
-- OCHISTKA: udalyaem testovye dannye (pered vstavkoy)
-- =============================================================================

DELETE FROM unbind_partner_process WHERE inn LIKE 'TC%';
DELETE FROM message_requests WHERE params::text LIKE '%"TC%';
DELETE FROM profiles WHERE inn LIKE 'TC%';
DELETE FROM taxpayer_registry WHERE inn LIKE 'TC%';
DELETE FROM taxpayers_on_dbo WHERE inn LIKE 'TC%';

-- =============================================================================
-- TC-02: IS_NOT_AUSN_CLIENT + aktivny period (KLyuCHEVOY SCENARIY PKAUSN-1753)
-- Do fiksa takie profili otfil'trovalis iz-za proverki registration_status = 'AUSN_CLIENT'
-- Posle fiksa - privyazka rabotaet dlya lyubogo statusa pri nalichii aktivnogo perioda
-- =============================================================================

INSERT INTO profiles (inn, permission, registration_status, bind_partner_status, bind_partner_attempts, created_date, updated_date)
VALUES ('TC02_IS_NOT_AUSN_CLIENT', 'TAXES', 'IS_NOT_AUSN_CLIENT', 'NOT_BIND', 0, NOW(), NOW());

INSERT INTO taxpayer_registry (inn, raw_periods, periods, status, created_date, updated_date)
VALUES (
    'TC02_IS_NOT_AUSN_CLIENT',
    '[{"actualStartDate":"2020-01-01", "actualEndDate": null}]',
    '[{"actualStartDate":"2020-01-01", "actualEndDate": null}]'::jsonb,
    'SENT',
    NOW(),
    NOW()
);

INSERT INTO taxpayers_on_dbo (inn, created_date, updated_date)
VALUES ('TC02_IS_NOT_AUSN_CLIENT', NOW(), NOW());

-- =============================================================================
-- TC-03: INIT + aktivny period
-- =============================================================================

INSERT INTO profiles (inn, permission, registration_status, bind_partner_status, bind_partner_attempts, created_date, updated_date)
VALUES ('TC03_INIT_STATUS', 'TAXES', 'INIT', 'NOT_BIND', 0, NOW(), NOW());

INSERT INTO taxpayer_registry (inn, raw_periods, periods, status, created_date, updated_date)
VALUES (
    'TC03_INIT_STATUS',
    '[{"actualStartDate":"2020-01-01", "actualEndDate": null}]',
    '[{"actualStartDate":"2020-01-01", "actualEndDate": null}]'::jsonb,
    'SENT',
    NOW(),
    NOW()
);

INSERT INTO taxpayers_on_dbo (inn, created_date, updated_date)
VALUES ('TC03_INIT_STATUS', NOW(), NOW());

-- =============================================================================
-- TC-04: IS_NOT_AUSN_CLIENT + NET aktivnogo perioda
-- Profil dolzhen byt propushen s logirovaniem NO_ACTIVE_AUSN_PERIOD
-- =============================================================================

INSERT INTO profiles (inn, permission, registration_status, bind_partner_status, bind_partner_attempts, created_date, updated_date)
VALUES ('TC04_NO_ACTIVE_PERIOD', 'TAXES', 'IS_NOT_AUSN_CLIENT', 'NOT_BIND', 0, NOW(), NOW());

INSERT INTO taxpayer_registry (inn, raw_periods, periods, status, created_date, updated_date)
VALUES (
    'TC04_NO_ACTIVE_PERIOD',
    '[{"actualStartDate":"2020-01-01", "actualEndDate":"2020-12-31"}]',
    '[{"actualStartDate":"2020-01-01", "actualEndDate":"2020-12-31"}]'::jsonb,
    'SENT',
    NOW(),
    NOW()
);

INSERT INTO taxpayers_on_dbo (inn, created_date, updated_date)
VALUES ('TC04_NO_ACTIVE_PERIOD', NOW(), NOW());

-- =============================================================================
-- TC-05: Uzhe privyazan (BIND)
-- Profil dolzhen byt propushen s logirovaniem BIND_PARTNER_STATUS_IS_NOT_NOT_BIND
-- =============================================================================

INSERT INTO profiles (inn, permission, registration_status, bind_partner_status, bind_partner_attempts, bind_partner_date, created_date, updated_date)
VALUES ('TC05_ALREADY_BOUND', 'TAXES', 'AUSN_CLIENT', 'BIND', 1, NOW(), NOW(), NOW());

INSERT INTO taxpayer_registry (inn, raw_periods, periods, status, created_date, updated_date)
VALUES (
    'TC05_ALREADY_BOUND',
    '[{"actualStartDate":"2020-01-01", "actualEndDate": null}]',
    '[{"actualStartDate":"2020-01-01", "actualEndDate": null}]'::jsonb,
    'SENT',
    NOW(),
    NOW()
);

INSERT INTO taxpayers_on_dbo (inn, created_date, updated_date)
VALUES ('TC05_ALREADY_BOUND', NOW(), NOW());

-- =============================================================================
-- TC-06: Aktivny process otvyazki (INIT)
-- Profil dolzhen byt propushen s logirovaniem ACTIVE_UNBIND_PARTNER_PROCESS_EXISTS
-- =============================================================================

INSERT INTO profiles (inn, permission, registration_status, bind_partner_status, bind_partner_attempts, created_date, updated_date)
VALUES ('TC06_ACTIVE_UNBIND', 'TAXES', 'AUSN_CLIENT', 'NOT_BIND', 0, NOW(), NOW());

INSERT INTO taxpayer_registry (inn, raw_periods, periods, status, created_date, updated_date)
VALUES (
    'TC06_ACTIVE_UNBIND',
    '[{"actualStartDate":"2020-01-01", "actualEndDate": null}]',
    '[{"actualStartDate":"2020-01-01", "actualEndDate": null}]'::jsonb,
    'SENT',
    NOW(),
    NOW()
);

INSERT INTO taxpayers_on_dbo (inn, created_date, updated_date)
VALUES ('TC06_ACTIVE_UNBIND', NOW(), NOW());

INSERT INTO unbind_partner_process (inn, outer_id, status, created_date, updated_date)
VALUES ('TC06_ACTIVE_UNBIND', 'tc06-outer-unbind', 'INIT', NOW(), NOW())
ON CONFLICT DO NOTHING;

-- =============================================================================
-- TC-06b: Aktivny process otvyazki (PROCESSING)
-- Dopолнительныy scenario s PROCESSING vmesto INIT
-- =============================================================================

INSERT INTO profiles (inn, permission, registration_status, bind_partner_status, bind_partner_attempts, created_date, updated_date)
VALUES ('TC06B_UNBIND_PROCESSING', 'TAXES', 'AUSN_CLIENT', 'NOT_BIND', 0, NOW(), NOW());

INSERT INTO taxpayer_registry (inn, raw_periods, periods, status, created_date, updated_date)
VALUES (
    'TC06B_UNBIND_PROCESSING',
    '[{"actualStartDate":"2020-01-01", "actualEndDate": null}]',
    '[{"actualStartDate":"2020-01-01", "actualEndDate": null}]'::jsonb,
    'SENT',
    NOW(),
    NOW()
);

INSERT INTO taxpayers_on_dbo (inn, created_date, updated_date)
VALUES ('TC06B_UNBIND_PROCESSING', NOW(), NOW());

INSERT INTO unbind_partner_process (inn, outer_id, status, created_date, updated_date)
VALUES ('TC06B_UNBIND_PROCESSING', 'tc06b-outer-unbind', 'PROCESSING', NOW(), NOW())
ON CONFLICT DO NOTHING;

-- =============================================================================
-- TC-11: INN est v profiles, no NET v taxpayers_on_dbo
-- Profil dolzhen byt propushen s logirovaniem NOT_IN_TAXPAYERS_ON_DBO
-- =============================================================================

INSERT INTO profiles (inn, permission, registration_status, bind_partner_status, bind_partner_attempts, created_date, updated_date)
VALUES ('TC11_NOT_IN_DBO', 'TAXES', 'AUSN_CLIENT', 'NOT_BIND', 0, NOW(), NOW());

INSERT INTO taxpayer_registry (inn, raw_periods, periods, status, created_date, updated_date)
VALUES (
    'TC11_NOT_IN_DBO',
    '[{"actualStartDate":"2020-01-01", "actualEndDate": null}]',
    '[{"actualStartDate":"2020-01-01", "actualEndDate": null}]'::jsonb,
    'SENT',
    NOW(),
    NOW()
);

-- taxpayers_on_dbo NE dobavlyaem - eto demonstriruet TC-11

-- =============================================================================
-- PROVERKA: vivesti vse vstavlennye dannye
-- =============================================================================

SELECT 'TC-02' AS tc, p.inn, p.registration_status, p.bind_partner_status
FROM profiles p WHERE p.inn = 'TC02_IS_NOT_AUSN_CLIENT';

SELECT 'TC-03' AS tc, p.inn, p.registration_status, p.bind_partner_status
FROM profiles p WHERE p.inn = 'TC03_INIT_STATUS';

SELECT 'TC-04' AS tc, p.inn, p.registration_status, p.bind_partner_status
FROM profiles p WHERE p.inn = 'TC04_NO_ACTIVE_PERIOD';

SELECT 'TC-05' AS tc, p.inn, p.registration_status, p.bind_partner_status
FROM profiles p WHERE p.inn = 'TC05_ALREADY_BOUND';

SELECT 'TC-06' AS tc, p.inn, p.bind_partner_status, upp.status AS unbind_status
FROM profiles p
LEFT JOIN unbind_partner_process upp ON upp.inn = p.inn
WHERE p.inn = 'TC06_ACTIVE_UNBIND';

SELECT 'TC-06b' AS tc, p.inn, p.bind_partner_status, upp.status AS unbind_status
FROM profiles p
LEFT JOIN unbind_partner_process upp ON upp.inn = p.inn
WHERE p.inn = 'TC06B_UNBIND_PROCESSING';

SELECT 'TC-11' AS tc, p.inn, tod.inn IS NOT NULL AS in_taxpayers_on_dbo
FROM profiles p
LEFT JOIN taxpayers_on_dbo tod ON tod.inn = p.inn
WHERE p.inn = 'TC11_NOT_IN_DBO';
