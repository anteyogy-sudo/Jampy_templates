
# -*- coding: utf-8 -*-

import datetime
from utils.utils import error_logger

@error_logger
def on_generate(report):
    
    date_start = report.date_start.value
    date_end = report.date_end.value
    
    if not date_start:
        date_start = datetime.datetime(2026, 1, 1)
    if not date_end:
        date_end = datetime.datetime(2026, 12, 31)
    
   
    sklad_id = report.sklad_id.value
    sklad_name = 'Все склады'
    
    if sklad_id:
        sql_sklad_name = "SELECT name FROM sklad_sklad WHERE id = %s" % sklad_id
        result_name = report.task.execute_select(sql_sklad_name)
        if result_name and len(result_name) > 0:
            sklad_name = result_name[0][0]
    
    period_start = date_start.strftime('%d.%m.%Y')
    period_end = date_end.strftime('%d.%m.%Y')
    
    
    sql_checks = """
        SELECT 
            COUNT(*) as checks_count,
            SUM(summa) as summa,
            AVG(summa) as avg_check,
            SUM(summa_credit) as card_sum,
            SUM(summa_skidki) as discounts
        FROM sklad_journal_checks
        WHERE "DATE" >= '%s' 
          AND "DATE" < '%s'
          AND (vozvrat != 1 OR vozvrat IS NULL)
          AND (deleted = 0 OR deleted IS NULL)
    """ % (date_start, date_end + datetime.timedelta(days=1))
    
    if sklad_id:
        sql_checks += " AND sklad = %s" % sklad_id
    
    result_checks = report.task.execute_select(sql_checks)
    
    if result_checks and len(result_checks) > 0:
        checks_count = result_checks[0][0]
        summa = result_checks[0][1]
        avg_check = result_checks[0][2]
        card_sum = result_checks[0][3]
        discounts = result_checks[0][4]
    else:
        checks_count = 0
        summa = 0
        avg_check = 0
        card_sum = 0
        discounts = 0
    
    
    sql_tovar = """
        SELECT 
            tov.name as tovar_name,
            SUM(ras.summa_roz) as total_summa,
            COUNT(*) as sales_count,
            SUM(ras.summa_roz) / NULLIF(SUM(ras.kol), 0) as avg_price
        FROM sklad_table_rashod ras
        JOIN sklad_spr_tovary tov ON tov.id = ras.tovar
        JOIN sklad_journal_checks sjc ON sjc.id = ras.owner_rec_id
        WHERE ras.deleted = 0
          AND sjc."DATE" >= '%s' 
          AND sjc."DATE" < '%s'
          AND (sjc.vozvrat != 1 OR sjc.vozvrat IS NULL)
          AND (sjc.deleted = 0 OR sjc.deleted IS NULL)
    """ % (date_start, date_end + datetime.timedelta(days=1))
    
    if sklad_id:
        sql_tovar += " AND sjc.sklad = %s" % sklad_id
    
    sql_tovar += """
        GROUP BY tov.name
        ORDER BY total_summa DESC
        LIMIT 10
    """
    
    result_tovar = report.task.execute_select(sql_tovar)
    
    
    sql_sklad = """
        SELECT 
            ss.name as sklad_name,
            COUNT(*) as checks_count,
            SUM(sjc.summa) as summa,
            AVG(sjc.summa) as avg_check,
            SUM(sjc.summa_credit) as card_sum,
            SUM(sjc.summa_skidki) as discounts
        FROM sklad_journal_checks sjc
        LEFT JOIN sklad_sklad ss ON sjc.sklad = ss.id
        WHERE sjc."DATE" >= '%s' 
          AND sjc."DATE" < '%s'
          AND (sjc.vozvrat != 1 OR sjc.vozvrat IS NULL)
          AND (sjc.deleted = 0 OR sjc.deleted IS NULL)
    """ % (date_start, date_end + datetime.timedelta(days=1))
    
    if sklad_id:
        sql_sklad += " AND sjc.sklad = %s" % sklad_id
    
    sql_sklad += """
        GROUP BY ss.id, ss.name
        ORDER BY summa DESC
    """
    
    result_sklad = report.task.execute_select(sql_sklad)
    
    
    title_data = {
        'period_start': period_start,
        'period_end': period_end,
        'sklad_name': sklad_name
    }
    report.print_band('title', title_data)
    
   
    total_data = {
        'checks_count': checks_count,
        'summa': round(summa, 2),
        'avg_check': round(avg_check, 2),
        'card_sum': round(card_sum, 2),
        'discounts': round(discounts, 2)
    }
    report.print_band('total', total_data)
    
    
    for row in result_tovar:
        tovar_name = row[0]
        total_summa = row[1]
        sales_count = row[2]
        avg_price = row[3]
        
        detail_data = {
            'tovar_name': tovar_name,
            'total_summa': round(total_summa, 2),
            'sales_count': sales_count,
            'avg_price': round(avg_price, 2)
        }
        report.print_band('ds', detail_data)
    
    
    for row in result_sklad:
        sklad_name_row = row[0]
        checks_count_row = row[1]
        summa_row = row[2]
        avg_check_row = row[3]
        card_sum_row = row[4] if row[4] else 0
        discounts_row = row[5] if row[5] else 0
        
        sklad_data = {
            'sklad_name': sklad_name_row,
            'checks_count': checks_count_row,
            'summa': round(summa_row, 2),
            'avg_check': round(avg_check_row, 2),
            'card_sum': round(card_sum_row, 2),
            'discounts': round(discounts_row, 2)
        }
        report.print_band('sklad', sklad_data)