#!/bin/env python
''' Module that run async to validate heartbeat entries '''
import time
import logging
from dba import Database

TOLERANCE_BETWEEN_RECORDS_IN_SECONDS=60

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('heartbeat_validation.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def heartbeat_check() -> list:
    ''' Function to check heartbeat entries '''
    with Database() as database:
        cursor = database.connection.cursor()
        cursor.execute(
            'SELECT identifier, created_at, created_by, creator_ip FROM heartbeat ' +
            'WHERE is_checked = FALSE ORDER BY created_by, creator_ip, created_at'
        )
        records = cursor.fetchall()
        if not records:
            return []

        # Dicionário para rastrear o timestamp da primeira ocorrência
        first_occurrence = {}
        updates = []
        # Processar cada registro
        for row in records:
            identifier, created_at, created_by, creator_ip = row
            key = (created_by, creator_ip)
            if key not in first_occurrence:
                # Primeira ocorrência desta combinação
                is_valid = True
                reason = f'⭕ PRIMEIRA OCORRÊNCIA DE {created_by}'
                first_occurrence[key] = created_at
            else:
                # Verificar se está dentro de 60 segundos da primeira ocorrência
                time_diff = (created_at - first_occurrence[key]).total_seconds()
                if time_diff < TOLERANCE_BETWEEN_RECORDS_IN_SECONDS:
                    is_valid = False
                    reason = f'❌ OCORRÊNCIA SUBSEQUENTE DE {created_by}'
                    first_occurrence[key] = created_at
                else:
                    # Nova primeira ocorrência (passou 60 segundos)
                    is_valid = True
                    reason = f'⭕ NOVA OCORRÊNCIA DE {created_by}'
                    first_occurrence[key] = created_at
            updates.append((is_valid, identifier, reason))
            status = 'TRUE ' if is_valid else 'FALSE'
            logger.info('ID: %s, Valid? %s, Reason: %s', str(identifier).rjust(10), status, reason)
        return updates

def heartbeat_apply(updates: list) -> None:
    ''' Function to apply heartbeat updates '''
    sql = 'UPDATE heartbeat SET is_valid = %s, is_checked = TRUE WHERE identifier = %s'
    with Database() as database:
        conn = database.connection
        cursor = conn.cursor()
        for is_valid, identifier, _ in updates:
            cursor.execute(sql, (is_valid, identifier))

        conn.commit()
        cursor.close()
        conn.close()

def heartbeat_validate() -> None:
    ''' Main function to check and apply heartbeat '''
    start_time = time.time()
    logger.info('🔍 Verificando os registros de telemetria...')
    updates = heartbeat_check()
    if not updates:
        logger.info('✅ Não há registros pendentes de validação!')
        return
    logger.info('📊 Resumo da checagem dos registros:')

    true_count = sum(1 for u in updates if u[0])
    false_count = sum(1 for u in updates if not u[0])

    logger.info('📝 Registros marcados como TRUE: %s', true_count)
    logger.info('📝 Registros marcados como FALSE: %s', false_count)

    middle_time = time.time()
    logger.info('⏳ Aplicando atualizações no banco de dados...')
    raise NotImplementedError()
    heartbeat_apply(updates)
    logger.info('📝 %d registros atualizados com sucesso!', len(updates))

    final_time = time.time()
    process_time = middle_time - start_time
    update_time = final_time - middle_time
    total_time = final_time - start_time
    logger.info('✅ Atualização concluída com sucesso!')
    logger.info("⏱️ Tempo de processamento dos registros: %ds", process_time)
    logger.info("⏱️ Tempo de atualização no banco de dados: %ds", update_time)
    logger.info("⏱️ Tempo total de execução da validação: %ds", total_time)

if '__main__' == __name__:
    heartbeat_validate()
