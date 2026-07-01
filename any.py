
import sys
import datetime
from calendar import monthrange, mdays
from utils.local_debug import runtime
from dateutil.relativedelta import relativedelta

def server_get_time(item, hours, lunch):
    # print 'hours', hours, 'lunch', lunch
    sys.stdout.flush()
    _hours = str(hours).split('.')
    h, m = 00, 00
    if len(_hours) > 1:
        h = int(_hours[0])
        m = int(_hours[1])
    else:
        h = hours
        
    h = '{:02}'.format(int(h))
    m = '{:<02}'.format(int(m))
    now = '{} {}:{}:00'.format(datetime.datetime.now().date(), h, m)
    now = datetime.datetime.strptime(now,'%Y-%m-%d %H:%M:%S')
    result = now-datetime.timedelta(minutes = lunch)
    return result.strftime('%H.%M')

def get_data(item, next_date, sklad_id, otdel, employee, dolgnost):
    field = """day_g{}, day{}, spr_kod_sheets.kod_text""".format(next_date.day, next_date.day)

    period_regist = '%s-%s-01' % (next_date.year, next_date.month)
    
    sql = """select %s
        from sklad_jour_timesheet j
        left join sklad_table_timesheet t on t.owner_rec_id=j.id
        left join sklad_spr_kod_sheets spr_kod_sheets on spr_kod_sheets.id=t.kod_sheet%s
        where j.deleted=0
        and j.sklad = %s 
        and j.otdel=%s
        and j.period_regist='%s'
        and t.employee=%s 
        and t.dolgnost = %s
        
        """ % (field, next_date.day, sklad_id, otdel, period_regist, employee, dolgnost)
    # print sql
    rows = item.task.execute_select(sql)
    result = []
    for day_g, day, sheets in rows:
        if day_g == None:
            day_g = '0.00'

        if day == None:
             day = '0.00'
             
        # print 'day_g', day_g, 'day', day, 'sheets', sheets
        sys.stdout.flush()            
        result = {'day_g': str(day_g), 'day': str(day), 'sheets':sheets}
    # print result
    return result
    
# @runtime
def following_calendar(item, date, weekday_name, sklad_id, otdel, employee, dolgnost):
    # print 'previous_calendar', date
    sys.stdout.flush()
    kol_day = mdays[date.month]#кол-во дней в месяце    
    dd = datetime.datetime.strptime('%s-%s-%s' % (date.year, date.month, kol_day),'%Y-%m-%d')
    next_date = dd
    
    weekdays_dict = {}
    while True:
        next_date = next_date + datetime.timedelta(days=1)
        index_weekday = next_date.weekday()#номер дня недели
        
        rest_data = {}
        if employee:
            rest_data = get_data(item, next_date, sklad_id, otdel, employee, dolgnost)
        
        weekdays_dict[index_weekday] = {'day': next_date.day, 'data': rest_data}
        
        if index_weekday == 6:
            break
    return weekdays_dict
    
# @runtime
def previous_calendar(item, date, weekday_name, sklad_id, otdel, employee, dolgnost):
    # print 'previous_calendar', date
    # sys.stdout.flush()
    next_date = date
    
    weekdays_dict = {}
    while True:
        next_date = next_date - datetime.timedelta(days=1)
        index_weekday = next_date.weekday()#номер дня недели
        
        rest_data = {}
        if employee:
            rest_data = get_data(item, next_date, sklad_id, otdel, employee, dolgnost)
        
        weekdays_dict[index_weekday] = {'day': next_date.day, 'data': rest_data}
        
        if index_weekday == 0:
            break
    return weekdays_dict


def get_sheets_name(item):
    sql = """select id, kod_text from sklad_spr_kod_sheets where deleted=0 """
    rows = item.task.execute_select(sql)
    result = {}
    for rec in rows:
        result[rec[0]] = rec[1]
    return result 

@runtime    
def get_data_calendar(item, id_calendar):
    fields = []
    for i in range(1, 32):
        fields.append('day_g%s' % i)
        fields.append('day%s' % i)
        # fields.append('kod_sheet%s' % i)
    
    field = ', '.join(fields)
    
    sql = """select %s from sklad_table_timesheet where id=%s""" % (field, id_calendar)
    # print sql
    rows = item.task.execute_select(sql)
    result = {}
    # sheets_name = get_sheets_name(item)
    # print 'sheets_name', sheets_name
    status_data_calendar = 0
    for rec in rows:
        for ind, val in enumerate(fields):
            result[val] = rec[ind]
            # if rec[ind] == 0:
            #     result[val] = ''
            status_data_calendar = 1
            # if val.find('kod_sheet')>=0 and rec[ind] != None:
            #     print 'rec[ind]', rec[ind]
            #     result[val] = sheets_name[rec[ind]]
    return result, status_data_calendar

@runtime
def server_generate_calendar(item, params):
    # print 'value', value
    value =  params['period_regist']
    sklad_id = params['sklad']
    employee = params['employee']
    dolgnost = params['dolgnost']
    otdel = params['otdel']
    
    id_calendar = params.get('id_calendar')
    data_calendar = None
    status_data_calendar = 0
    if id_calendar != None and id_calendar>0:
        data_calendar, status_data_calendar = get_data_calendar(item, id_calendar)
    
    
    sys.stdout.flush()
    now_date = datetime.datetime.strptime(value,'%Y-%m-%d')

    weekday_name = ['Пн', 'ВТ', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

    res_previous_calendar = previous_calendar(item, now_date, weekday_name, sklad_id, otdel, employee, dolgnost)
    res_following_calendar = following_calendar(item, now_date, weekday_name, sklad_id, otdel, employee, dolgnost)

    year = now_date.year
    month = now_date.month
    # print 'month', month
    last_day = monthrange(year, month)[1]#последний день месяца
    # print 'last_day', last_day
    # sys.stdout.flush()
    weekdays_dict  = {}
    data = []
    index_first_day = 0
    

    for i in range(last_day):
        day = i+1
        tmp_day = day

        if len(str(day)) == 1:
            tmp_day = '0%s' % str(i+1)

        days = datetime.datetime.strptime('%s-%s-%s' % (year, month, tmp_day),'%Y-%m-%d')
        index_weekday = days.weekday()#номер дня недели
        week = weekday_name[index_weekday]#название дня недели
        
        if day == 1:
            index_first_day = index_weekday -1
        if weekdays_dict.get(index_weekday, False) == False:
            weekdays_dict[index_weekday] = []

        data = weekdays_dict[index_weekday]
        data.append(['day%s' % day, 'day_g%s' % day])
        weekdays_dict[index_weekday] = data


    maxx = 0
    for key, val in weekdays_dict.iteritems():
        if index_first_day >= 0:
            # print 'insert', key, val
            weekdays_dict[key].insert(0, ['None', 'None'])
            index_first_day -= 1
        else:
            if len(weekdays_dict[key]) < 6:
                append = True
                if month == 2:
                    for v in val:
                        # print 'v', v
                        if v[0].find('29') >= 0:
                            append = False
                        else:
                            append = True
                if append:
                    weekdays_dict[key].append(['None', 'None'])
        
        if key == 0:
            maxx = len(weekdays_dict[key])

    for key, val in weekdays_dict.iteritems():        
        if maxx > len(weekdays_dict[key]):
            s = maxx - len(weekdays_dict[key])
            while s>0:
                weekdays_dict[key].append(['None', 'None'])
                s-=1        

    hourse = get_hourse(item, sklad_id)
    hourse_work_value, not_work_apteka = time_hourse_sklad(item, hourse['hours'], value)

    result = {'weekdays_dict': weekdays_dict, 
                'hourse': hourse, 
                'hourse_work_value': hourse_work_value,#часы работы аптеки по дням неделям
                'previous_calendar':res_previous_calendar, 
                'following_calendar': res_following_calendar,
                'data_calendar': [data_calendar, status_data_calendar]
    }
    return result

@runtime
def get_hourse(item, sklad_id):
    spr_sklad = item.task.spr_sklad.copy()
    spr_sklad.set_where(id=sklad_id)
    spr_sklad.open()

    result = [
        {'value': spr_sklad.hours_1.value, 'disabled': spr_sklad.day_1.value},
        {'value': spr_sklad.hours_2.value, 'disabled': spr_sklad.day_2.value}, 
        {'value': spr_sklad.hours_3.value, 'disabled': spr_sklad.day_3.value},
        {'value': spr_sklad.hours_4.value, 'disabled': spr_sklad.day_4.value},
        {'value': spr_sklad.hours_5.value, 'disabled': spr_sklad.day_5.value},
        {'value': spr_sklad.hours_6.value, 'disabled': spr_sklad.day_6.value},
        {'value': spr_sklad.hours_7.value, 'disabled': spr_sklad.day_7.value}
    ]
    return {'hours': result, 'full_time': spr_sklad.full_time.value};

    
def get_grafik(value):
    work = 5
    relax = 2
    if value == 1:
        work = 2
    if value == 3:
        work=6
        relax = 1
    return work, relax

def get_lastworkday(item, period_regist, days, id_sklad, id_employee, owner_id, dolgnost, id_otdel):
    # print 'get_lastworkday', 'period_regist', period_regist
    # print days
    content = []
    jour_timesheet = item.task.jour_timesheet.copy()
    jour_timesheet.set_where(sklad=id_sklad, otdel=id_otdel)
    jour_timesheet.set_order_by('-period_regist')
    jour_timesheet.open()
    # print 'jour_timesheet', jour_timesheet.record_count()
    fields = []
    for i in range(1, 32):
        fields.append('day_g%s' % i)

    # print fields
    fields.reverse()
    # print fields

    if jour_timesheet.record_count() > 0:
        for jour in jour_timesheet:
            if jour.id.value == owner_id:
                continue
            # print 'jour_timesheet', jour_timesheet.record_count()
            # print 'owner_id', owner_id, 'jour_timesheet.id', jour_timesheet.id.value
            table_timesheet = item.task.table_timesheet.copy()
            table_timesheet.set_where(employee=id_employee, owner_rec_id=jour.id.value, dolgnost=dolgnost,
            dop_tabel=False)
            table_timesheet.set_order_by('-id')
            table_timesheet.open()
    
            period_regist = str(jour_timesheet.period_regist.value)
            # print 'period_regist', period_regist
            # print 'table_timesheet',table_timesheet.record_count()
            
            breaks = False
            count_ = 0

            for rec in table_timesheet:
                breaks = False
                for field in fields:
                    field_value = rec.field_by_name(field).value
                    if field_value>0:
                        # print 'field', field
                        sys.stdout.flush()
                        ind_day = field.split('day_g')[1]
                        content.append([ind_day, field_value])

                        prev_day = int(ind_day) - 1
                        prev_field_value = rec.field_by_name('day_g%s' % prev_day).value
                        if prev_field_value>0:
                            content.append(['%s' % prev_day, prev_field_value])
                        breaks = True
                        break

                if breaks:
                    # print 'rec', rec.id.value
                    sys.stdout.flush()
                    break
            if breaks:
                # print 'count_', count_
                sys.stdout.flush()
                break

    # print 11, days
    # print 111, content
    one_day_work = True#сколько смент отработал: True - одна смена, False - больше одной смены 
    # print content
    if len(content) > 0:
        if len(content) >= 2:
            maxx = [0, 0]
            one_day_work = False
            for r in content:
                if r[0] >= maxx[0]:
                    maxx = r
            content = [maxx]

        days = content
        # print 22, days
    

    year, month, day = period_regist.split('-')
    result = None
    for day in days:
        if day[1] != 0:
            result = day[0]

    if result:
        result = '%s-%s-%s' % (year, month, result)
    return (result, one_day_work)
    

def get_work_value(value, count_work, count_relax, relax):
    if count_work < relax:
        count_work += 1
    elif count_relax < relax:
        count_relax += 1
        value = 0

    if count_relax == relax:
        count_relax = 0
        count_work = 0
    return (value, count_work, count_relax)


def grafik_two_two(item, params):#график работы 2*2
    print 'grafik_two_two'
    sys.stdout.flush()
    spr_params = item.task.spr_params.copy()
    spr_params.open()
    
    days = params['days']
    period_regist = params['period_regist']
    relax = params['relax']
    hourse_value = params['hourse_value']
    not_work_apteka = params['not_work_apteka']
    hourse_work = params['hourse_work']
    sklad = params['sklad']
    employee = params['employee']
    owner_id = params['owner_id']
    dolgnost = params['dolgnost']
    id_otdel = params['otdel']
    # lunch = params['lunch']

    day_select = params.get('day_select', 0)
    if day_select == None: day_select=0
    # print 'day_select', day_select
    sys.stdout.flush()
    result = {'status':0, 'content':[]}
    content = []
    
    weekday_name = ['Пн', 'ВТ', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
    dd = datetime.datetime.strptime(period_regist,'%Y-%m-%d')
    count_work = 2
    count_relax = 0
    if int(day_select) == 0:
        last_workday, one_day_work = get_lastworkday(item, period_regist, days, sklad, \
                    employee, owner_id, dolgnost, id_otdel)
        print 'last_workday', last_workday
        sys.stdout.flush()
        if last_workday == None:
            result = {'status':1, 'content':content}
            return result
    
        year, month, dday = period_regist.split('-')
        # print 'one_day_work', one_day_work
        data_dop = []
        if one_day_work:
            tmp_date = datetime.datetime.strptime(last_workday,'%Y-%m-%d')
            print 'tmp_date', tmp_date
            sys.stdout.flush()
            while True:
                value = hourse_value
                # if lunch:
                #     value = server_get_time(item, hourse_value, lunch)
                
                tmp_date = tmp_date + datetime.timedelta(days=1)
                index_week = tmp_date.weekday()
    
                # if hourse_work.get(index_week, None):
                #     if value > hourse_work[index_week]:
                #         value = hourse_work[index_week]

                if hourse_work.get(index_week, None):
                    if float(value) > float(hourse_work[index_week]):
                        # print 'value', value, 'hourse_work[index_week]', hourse_work[index_week]
                        value = float(hourse_work[index_week])
                        # if lunch:
                        #     value = float(server_get_time(item, float(hourse_work[index_week]), lunch))
                        
                if index_week in not_work_apteka:
                    value = 0
                    
                value = get_value_grafik_change(item, value, tmp_date, day_select)
                
                data_dop = [tmp_date.day, weekday_name[index_week], value]
                # print 'dop', data_dop[0], '-', data_dop[1], '-', data_dop[2]
                content.append(data_dop)
    
                if not index_week in not_work_apteka:
                    break
            last_workday = str(tmp_date.date())
    
        # print 'last_workday', last_workday
        start_date = last_workday
        start_date = datetime.datetime.strptime(start_date,'%Y-%m-%d')
    else:
        start_date = datetime.datetime.strptime('%s-%s-%s' % (dd.year, dd.month, day_select),'%Y-%m-%d')-datetime.timedelta(days=1)
        count_work = 0

    next_date = datetime.datetime.strptime(str(start_date).split(' ')[0],'%Y-%m-%d')

    kol_day = mdays[dd.month]
    # print 'dd.month', dd.month
    last_day = monthrange(dd.year, dd.month)[1]#последний день месяца
    print 'last_day', last_day
    if kol_day == 28 and last_day == 29:
        kol_day = 29

    dd = datetime.datetime.strptime('%s-%s-%s' % (dd.year, dd.month, kol_day),'%Y-%m-%d')

     
    # print 'kol_day', kol_day
    print 'dd', dd
    print 'next_date', next_date
    sys.stdout.flush()
    print '---content', content
    sys.stdout.flush()
    count_value = 0

    while True:
        value = hourse_value
        # if lunch:
        #     value = server_get_time(item, hourse_value, lunch)        
        # print 'next_date', type(next_date), next_date
        next_date = next_date + datetime.timedelta(days=1)
        index_week =  next_date.weekday()#номер дня недели
        # print index_week, 'next_date', next_date
        now_work = ''
        if index_week in not_work_apteka:
            now_work = '*'
            value = 0
        else:
            value, count_work, count_relax = get_work_value(value, count_work, count_relax, 2)

        if value:
            count_value += 1
        # if hourse_work.get(index_week, None):
        #     if value > hourse_work[index_week]:
        #         value = hourse_work[index_week]

        if hourse_work.get(index_week, None):
            if float(value) > float(hourse_work[index_week]):
                # print 'value', value, 'hourse_work[index_week]', hourse_work[index_week]
                value = float(hourse_work[index_week])
                # if lunch:
                #     value = float(server_get_time(item, float(hourse_work[index_week]), lunch))
        if dd.month == next_date.month:
            data = [next_date.day, weekday_name[index_week], value]
            content.append(data)
        
        # if spr_params.kod_organiz.value == 40035:
        #     if count_value == 15 and last_day == 31:
        #         break
        print '--', dd, next_date
        sys.stdout.flush()
        if dd == next_date:
            break

    print 'content', content
    result = {'status':0, 'content':content}
    return result

def get_not_work(item, year, month):
    sql = """select d_day, type_day 
        from sklad_produc_calendar
        where deleted=0 and d_year={} and d_month={}""".format(year, month)
    rows = item.task.execute_select(sql)
    result = {}
    for day, type_day in rows:
        if type_day >= 1:
            result[day] = type_day
    return result
        

def get_value_grafik_change(item, value, next_date, day_select):
    if day_select != None:
        if int(next_date.day) < int(day_select):
            value = 0            
    return value 

def grafik_five_two(item, period_regist, hourse_value, hourse_work, lunch=None, day_select=None):#график работы 5*2
    # print 'grafik_five_two', hourse_value, hourse_work
    print 'grafik_five_two'
    sys.stdout.flush()
    weekday_name = ['Пн', 'ВТ', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
    
    dd = datetime.datetime.strptime(period_regist,'%Y-%m-%d')
    print 'dd', dd
    tmp_dd = dd + relativedelta(months=1)
    tmp_dd = '%s-%s-01' % (tmp_dd.year, tmp_dd.month)
    tmp_dd = datetime.datetime.strptime(str(tmp_dd),'%Y-%m-%d') -  datetime.timedelta(days=1)
    kol_day = tmp_dd.day#кол-во дней в месяце
    print 'kol_day', kol_day
    sys.stdout.flush()
    # kol_day = mdays[dd.month]#кол-во дней в месяце
    
    year, month, dday = period_regist.split('-')
    start_month = '%s-%s-01' % (year, month)
    start_month = datetime.datetime.strptime(start_month, '%Y-%m-%d')    
    
    start_week = start_month
    next_date = start_month
    
    
    index_week =  next_date.weekday()#номер дня недели
    if index_week != 0:
        while True:
            next_date = next_date - datetime.timedelta(days=1)
            index_week =  next_date.weekday()#номер дня недели
            if index_week == 0:
                start_week = next_date
                break

    print 'start_week', start_week, weekday_name[start_week.weekday()]
    # print 'start_month', start_month, weekday_name[start_month.weekday()], start_month.weekday()
    not_work = get_not_work(item, year, month)

    count_work = 1
    count_relax = 2
    next_date = start_week
    content = []
    print 'start_month.weekday()', start_month.weekday()
    sys.stdout.flush()
    count = 0 - start_month.weekday()
    
        
    while True:
        value = hourse_value
        # if lunch:
        #     value = float(server_get_time(item, hourse_value, lunch))
        next_date = next_date + datetime.timedelta(days=1)
        index_week =  next_date.weekday()#номер дня недели
        
        # print 'value', value
        # print 'hourse_work[index_week]', hourse_work[index_week]
        # sys.stdout.flush()
        if hourse_work.get(index_week, None):
            if float(value) > float(hourse_work[index_week]):
                value = float(hourse_work[index_week])
                # print 'value', value, 'hourse_work[index_week]', hourse_work[index_week]
                # if lunch:
                #     value = float(server_get_time(item, float(hourse_work[index_week]), lunch))

        if index_week in [5, 6]:
            if next_date.day in not_work:
                value = 0
            # value = 0
        
        value = get_value_grafik_change(item, value, next_date, day_select)


        count += 1
        if count == 0: count = 1
        
        if count >= 0:
            data = [next_date.day, weekday_name[index_week], value]
            print 'data', data
            sys.stdout.flush()
            content.append(data)        
            
        
        if count > 0 and count % kol_day == 0:
            print count
            sys.stdout.flush()
            break
    
    # print 'done'
    result = {'status': 0, 'content':content, 'not_work':not_work}
    return result
        

def grafik_six_one(item, period_regist, hourse_value, hourse_work, day_select=None):#график работы 6*1
    print 'grafik_six_one'
    sys.stdout.flush()
    weekday_name = ['Пн', 'ВТ', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
    
    # dd = datetime.datetime.strptime(period_regist,'%Y-%m-%d')
    dd = datetime.datetime.strptime(period_regist,'%Y-%m-%d')
    print 'dd', dd
    tmp_dd = dd + relativedelta(months=1)
    tmp_dd = '%s-%s-01' % (tmp_dd.year, tmp_dd.month)
    tmp_dd = datetime.datetime.strptime(str(tmp_dd),'%Y-%m-%d') -  datetime.timedelta(days=1)
    kol_day = tmp_dd.day#кол-во дней в месяце
    print 'kol_day', kol_day    
    sys.stdout.flush()
    # kol_day = mdays[dd.month]#кол-во дней в месяце
    
    year, month, dday = period_regist.split('-')
    start_month = '%s-%s-01' % (year, month)
    start_month = datetime.datetime.strptime(start_month, '%Y-%m-%d')    
    
    start_week = start_month
    next_date = start_month 
    
    index_week =  next_date.weekday()#номер дня недели
    if index_week != 0:
        while True:
            next_date = next_date - datetime.timedelta(days=1)
            index_week =  next_date.weekday()#номер дня недели
            if index_week == 0:
                start_week = next_date
                break

    # print 'start_week', start_week, weekday_name[start_week.weekday()]
    # print 'start_month', start_month, weekday_name[start_month.weekday()], start_month.weekday()

    next_date = start_week
    
    content = []
    count = 0 - start_month.weekday()
    print 'start_month', start_month.weekday()
    print 'count start', count
    sys.stdout.flush()
    
    while True:
        value = hourse_value
        # if lunch:
        #     value = float(server_get_time(item, hourse_value, lunch))

        next_date = next_date + datetime.timedelta(days=1)
        index_week =  next_date.weekday()#номер дня недели

        # if hourse_work.get(index_week, None):
        #     if value > hourse_work[index_week]:
        #         value = hourse_work[index_week]

        if hourse_work.get(index_week, None):
            if float(value) > float(hourse_work[index_week]):
                # print 'value', value, 'hourse_work[index_week]', hourse_work[index_week]
                value = float(hourse_work[index_week])
                # if lunch:
                #     value = float(server_get_time(item, float(hourse_work[index_week]), lunch))

        if index_week in [6]:
            value = 0
            
        # print data
        count += 1
        if count == 0: count = 1
        # print 'count', count
        
        value = get_value_grafik_change(item, value, next_date, day_select)

        if count >= 0:
            data = [next_date.day, weekday_name[index_week], value]
            # print data[0], '-', data[1], '-', data[2]
            content.append(data)        
        
        if count > 0 and count % kol_day == 0:
            print '- count', count
            sys.stdout.flush()
            break
    
    # print 'done'
    result = {'status': 0, 'content':content}
    return result

def grafik_seven_zero(item, params, hourse_work, day_select=None):#график работы 7*7
    print 'grafik_seven_zero'
    sys.stdout.flush()
    days = params['days']
    period_regist = params['period_regist']
    hourse_value = params['hourse_value']
    sklad = params['sklad']
    employee = params['employee']
    owner_id = params['owner_id']
    dolgnost = params['dolgnost']
    id_otdel = params['otdel']
    
    weekday_name = ['Пн', 'ВТ', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

    dd = datetime.datetime.strptime(period_regist,'%Y-%m-%d')
    kol_day = mdays[dd.month]#кол-во дней в месяце

    dd = datetime.datetime.strptime('%s-%s-%s' % (dd.year, dd.month, kol_day),'%Y-%m-%d')
    
    year, month, dday = period_regist.split('-')
    start_month = '%s-%s-01' % (year, month)
    start_month = datetime.datetime.strptime(start_month, '%Y-%m-%d')    
    
    start_week = start_month
    next_date = start_month

    # print
    # print 'next_date', next_date
    index_week =  next_date.weekday()#номер дня недели
    if index_week != 0:
        while True:
            next_date = next_date - datetime.timedelta(days=1)
            index_week =  next_date.weekday()#номер дня недели
            if index_week == 0:
                start_week = next_date
                break

    print 'start_week', start_week, weekday_name[start_week.weekday()]
    print 'start_month', start_month, weekday_name[start_month.weekday()], start_month.weekday()
    sys.stdout.flush()
    next_date = start_week
    content = []
    first = False
    while True:
        value = hourse_value
        # if lunch:
        #     value = float(server_get_time(item, hourse_value, lunch))
        if first:        
            next_date = next_date + datetime.timedelta(days=1)
        first = True
        index_week =  next_date.weekday()#номер дня недели

        # if hourse_work.get(index_week, None):
        #     if value > hourse_work[index_week]:
        #         value = hourse_work[index_week]

        if hourse_work.get(index_week, None):
            if float(value) > float(hourse_work[index_week]):
                value = float(hourse_work[index_week])
                # if lunch:
                #     print 'value', value
                #     value = float(server_get_time(item, float(value), lunch))
        
        value = get_value_grafik_change(item, value, next_date, day_select)
                        
        data = [next_date.day, weekday_name[index_week], value]
        # print next_date, '\t', data[0], '-', data[1], '-', data[2]
        content.append(data)        
        
        if dd == next_date:
            # print 'break'
            break
    
    # print 'done'
    result = {'status': 0, 'content':content}
    return result

# @runtime
def get_kod_sheets_not_work(item, not_work_apteka, period_regist, grafik):
    spr_params = item.task.spr_params.copy()
    spr_params.open()

    sql = """select id, kod_text from sklad_spr_kod_sheets where kod_int='01'"""
    rows = item.task.execute_select(sql)
    id_sheets = {'id':0, 'text': ''}
    for _id, kod_text in rows:
        id_sheets = {'id':_id, 'text': kod_text}
    
    result = []
    if not spr_params.kod_sheets.value:
        return result
        
    dd = datetime.datetime.strptime(period_regist,'%Y-%m-%d')
    next_date = dd
    kol_day = mdays[dd.month]
    dd = datetime.datetime.strptime('%s-%s-%s' % (dd.year, dd.month, kol_day),'%Y-%m-%d')

    exist_day = []
    while True:
        next_date = next_date + datetime.timedelta(days=1)
        index_week =  next_date.weekday()#номер дня недели
        # print 'next_date', next_date, index_week
        # sys.stdout.flush()
        
        if index_week in not_work_apteka:
            result.append(['kod_sheet%s' % next_date.day, spr_params.kod_sheets.value, spr_params.kod_sheets.display_text])
            exist_day.append(next_date.day)

        if dd == next_date:
            break    

    for rec in grafik:
        day = rec[0]
        val = rec[0]
        # print day, val
        if not day in exist_day:
            exist_day.append(day)
            if val > 0:
                result.append(['kod_sheet%s' % day, id_sheets['id'], id_sheets['text']])
            else:
                result.append(['kod_sheet%s' % day, spr_params.kod_sheets.value, spr_params.kod_sheets.display_text])
    for i in range(1,32):
        if not i in exist_day:
            result.append(['kod_sheet%s' % i, spr_params.kod_sheets.value, spr_params.kod_sheets.display_text])
    
    return result

# @runtime
def time_hourse_sklad(item, res_hourse, period_regist):
    hourse_work = {}
    not_work_apteka = []
    for indx, hourse in enumerate(res_hourse):
        # print 'hourse', hourse
        if hourse['disabled'] == False:
            not_work_apteka.append(indx)
        else:
            time_split = hourse['value'].split('-')
            if len(time_split) == 2:
                nach_time = datetime.datetime.strptime('%s %s' % (period_regist, time_split[0]), '%Y-%m-%d %H:%M')
                kon_time  = datetime.datetime.strptime('%s %s' % (period_regist, time_split[1]), '%Y-%m-%d %H:%M')
                # print 'nach_time', nach_time, 'kon_time', kon_time
                delta = str(kon_time - nach_time).split(':')
                # print 'delta', delta
                hourse_work[indx] = float('%s.%s' % (delta[0], delta[1]))
    return hourse_work, not_work_apteka

def reset_day_g(item, id_rec):
    fields = []
    for i in range(1, 32):
        fields.append('day_g{}=null'.format(i))
    sql = """update sklad_table_timesheet set {} where id={}""".format(','.join(fields), id_rec)
    item.task.execute(sql)
    
    
def get_time_hourse(item, sklad, period_regist, _day):
    
    
    period_regist_list = period_regist.split('-')
    # datetime.datetime.strptime(date_file,'%Y-%m-%d %H:%M:%S').date()
    
    today = datetime.datetime.strptime('%s-%s-%s 00:00:00' % (str(period_regist_list[0]), int(period_regist_list[1]), int(_day)), '%Y-%m-%d %H:%M:%S').date()
    weekday = today.weekday()
    
    print 'sklad', sklad, 'period_regist', period_regist,  'weekday', weekday
    sys.stdout.flush()
    
    res_hourse = get_hourse(item, sklad)['hours']
    not_work_apteka = []#индексы не рабочик дней недель аптеки
    print 'res_hourse',res_hourse
    sys.stdout.flush()
    hourse_work, not_work_apteka = time_hourse_sklad(item, res_hourse, period_regist)
    print 'not_work_apteka', not_work_apteka
    print 'hourse_work', hourse_work
    sys.stdout.flush()
    return hourse_work[weekday]
    

def update_grafik_employee(item, id_employee, grafik):
    sql = """update sklad_spr_employees set grafik={} where id = {}""".format(grafik, id_employee)
    item.task.execute(sql)

def set_holiday_period(item, params, res_sheets):
    print 'set_holiday_period'
    sys.stdout.flush()
    
    result = res_sheets
    stary_day, end_day = params.get('holiday_period', [0, 0])
    
    if stary_day<>0 and end_day<>0:
        spr_kod_sheets = item.task.spr_kod_sheets.copy();
        spr_kod_sheets.set_where(kod_text='ОТ');
        spr_kod_sheets.open();        
        if spr_kod_sheets.record_count():
            for i in range(stary_day, end_day+1):
                fields = 'kod_sheet%s' % i
                for indx, value in enumerate(res_sheets):
                    if value[0] == fields:
                        result[indx][1] = spr_kod_sheets.id.value
                        result[indx][2] = spr_kod_sheets.kod_text.value
    return result
    

def reset_hourse_holiday(params, result):#сбросить часы графика, если отпуск
    stary_day, end_day = params.get('holiday_period', [0, 0])        
    if stary_day != None and end_day != None:
        if stary_day != 0 and end_day != 0:
            new_content = []
            for rec in result['content']:
                print 'stary_day', stary_day,  'end_day', end_day
                sys.stdout.flush()
                holiday_period = range(stary_day, end_day+1)
                new_rec = rec
                if rec[0] in holiday_period:
                    new_rec[2]=0
                new_content.append(new_rec)
            result['content'] = new_content
        sys.stdout.flush()
    return result
    
@runtime
def server_geneare_grafik(item, params):
    
    print 'server_geneare_grafik'
    print 'params', params
    sys.stdout.flush()
    grafik = params['grafik']
    period_regist = params['period_regist']
    days = params['days']
    now_date = params['now_date']
    sklad = params['sklad']
    hourse_value = params['hourse_value']
    employee = params['employee']
    owner_id = params['owner_id']
    dolgnost = params['dolgnost']
    # lunch = params['lunch']
    id_rec = params['id_rec']
    
    copy_table = params.get('copy_table', False)
    
    update_grafik_employee(item, employee, grafik)

    
    day_select = params.get('day_select', 0)

    work, relax = get_grafik(grafik)
    res_hourse = get_hourse(item, sklad)['hours']
    not_work_apteka = []#индексы не рабочик дней недель аптеки
    
    hourse_work, not_work_apteka = time_hourse_sklad(item, res_hourse, period_regist)

    if len(not_work_apteka) == 2:
        work, relax = 5, 2

    # res_sheets, id_sheets = get_kod_sheets_not_work(item, not_work_apteka, period_regist)

    result = {'status': 0, 'content':[], 'sheets':[]}
    if grafik == 1:
        param = {
            'days': days, 'period_regist': period_regist, 
            'work': work, 'relax': relax,
            'hourse_value': hourse_value, 
            'not_work_apteka': not_work_apteka, 
            'hourse_work':hourse_work,
            'employee': employee,
            'sklad': sklad,
            'owner_id': owner_id,
            'dolgnost':dolgnost,
            'otdel': params['otdel'],
            'day_select': day_select,
            # 'lunch':lunch
        }
        res = grafik_two_two(item, param)
        result.update(res)
        
    if grafik in [2, 5, 6]:
        res = grafik_five_two(item, period_regist, hourse_value, hourse_work, day_select=day_select)
        result.update(res)

    if grafik == 3:
        res = grafik_six_one(item, period_regist, hourse_value, hourse_work, day_select=day_select)
        result.update(res)

    if grafik == 4:    
        res = grafik_seven_zero(item, params, hourse_work, day_select=day_select)
        result.update(res)

    reset_day_g(item, id_rec)#очищаем график рабочего времени        
    
    res_sheets = get_kod_sheets_not_work(item, not_work_apteka, period_regist, result['content'])
    
    #2023-11-20 1639 - убрал подсчет отпуска. и на клиенте убрал поля выбора отпуска
    #begin
    # res_sheets = set_holiday_period(item, params, res_sheets)
    #end
    
    # print '\nres_sheets', res_sheets
    print '\nresult', result
    sys.stdout.flush()
    result['sheets'] = res_sheets
    result['grafik'] = grafik
    
    if grafik <> 1:#2/2
        result.update(reset_hourse_holiday(params, result))
    
    if copy_table:
        spr_params = item.task.spr_params.copy()
        spr_params.open()
        value = result['content']
        sheets_value = result['sheets']
        fields = []
        sheets_value_vihodnoy = {}
        for rec in value:
            field_name = 'day_g{}'.format(rec[0]);
            # print field_name, rec[2]
            fields.append('{}={}'.format(field_name, rec[2]))
            if rec[2] == 0:
                sheets_value_vihodnoy[int(rec[0])] = spr_params.kod_sheets.value
            
        for rec in sheets_value:
            
            num = rec[0].split('kod_sheet')[1]
            val = sheets_value_vihodnoy.get(int(num), rec[1])
            
            fields.append('{}={}'.format(rec[0], val))
            
        # result.append(['kod_sheet%s' % next_date.day, id_sheets['id'], id_sheets['text']])            
        fields.insert(0, 'grafik=%s' % grafik)
        sql = """update sklad_table_timesheet set {} where id={}""".format(', '.join(fields), id_rec)
        print 'sql', sql
        item.task.execute(sql)

    
    return result




def locate_records_grafik(item, params):
    print 'locate_records_grafik'
    print 'params', params
    sys.stdout.flush()
    table_timesheet = item.task.table_timesheet.copy()
    table_timesheet.set_where(employee=params['employee'], #dolgnost=params['dolgnost'], 
            owner_rec_id=params['owner_rec_id'])
    table_timesheet.open()
    print 'table_timesheet', table_timesheet.record_count()
    sys.stdout.flush()
    result = False
    for rec in  table_timesheet:
        # print 'rec.id.value', rec.id.value
        result = True
    return result
    
def server_fill_full_tabel(item, id_rec):
    print 'server_fill_full_tabel'
    sys.stdout.flush()
    fileds_day_graf = []
    fileds_day_tabel = []
    for i in range(1, 32):
        fileds_day_graf.append('day_g{}'.format(i))
        fileds_day_tabel.append('day{}'.format(i))
    
    records = []
    sql = """select {} from sklad_table_timesheet where id={}""".format(', '.join(fileds_day_graf), id_rec)
    rows = item.task.execute_select(sql)
    for rec in rows:
        records = rec
            
    sql = """select {} from sklad_table_timesheet where id={}""".format(', '.join(fileds_day_tabel), id_rec)
    rows = item.task.execute_select(sql)
    fields_update = []
    
    for rec in rows:
        for ind, val in enumerate(rec):
            if not val:
                val = 'null'
            fields_update.append('{}={}'.format(fileds_day_tabel[ind], records[ind]))    
            
    sql = """update sklad_table_timesheet set {} where id={}""".format(', '.join(fields_update), id_rec)
    print sql
    sql = sql.replace('None', 'null')
    sql = sql.replace('none', 'null')
    item.task.execute(sql)
    
    sql = """select {} from sklad_table_timesheet where id={}""".format(', '.join(fileds_day_tabel), id_rec)
    rows = item.task.execute_select(sql)    
    
    return rows;

def get_produc_calendar(item, value):
    sql = """select period_regist from sklad_jour_timesheet where id=%s""" % value
    rows = item.task.execute_select(sql)
    period_regist = ''
    for _period_regist, in rows:
        period_regist = str(_period_regist)
    print 'get_produc_calendar'
    print 'period_regist', period_regist
    year, month, d = period_regist.split('-')
    if month[0] == '0':
        month = int(month[1])

    type_day = {0: 'Рабочий день',  1: 'Выходной', 2: 'Сокращённый рабочий день'}
    mask = {1:1, 2:3}        

    sql = """select coalesce(type_day, 0), d_day
    from sklad_produc_calendar
    where deleted=0 and d_month={month} and d_year = {year}""".format(month=month,
                year=year)
    print 'sql', sql
    rows = item.task.execute_select(sql)
    result = {}
    status = False
    for type_day, d_day in rows:
        result[d_day] = type_day   
        status = True
        
    return {'result':result, 'status':status}
    
    
def get_last_grafik(item, employee, owner_rec_id):
    # print 'get_last_grafik'
    # print 'employee', employee,  'owner_rec_id', owner_rec_id
    # sys.stdout.flush()
    sql = """select period_regist, sklad, otdel from sklad_jour_timesheet where id={}""".format(owner_rec_id)
    rows = item.task.execute_select(sql)
    end_date, sklad, otdel = None, None, None

    for period_regist, _sklad, _otdel in rows:
        end_date, sklad, otdel = period_regist, _sklad, _otdel

    # print 'end_date', end_date
    # sys.stdout.flush()
    end_date = datetime.datetime.strptime(str(end_date), '%Y-%m-%d').date()
    
    start_date = end_date - relativedelta(months=1)
    end_date = end_date + relativedelta(months=1)
    
    sql = """select jour_timesheet.id 
        from sklad_jour_timesheet as jour_timesheet
        left join sklad_table_timesheet as table_timesheet on table_timesheet.owner_rec_id=jour_timesheet.id
        where jour_timesheet.deleted=0 and jour_timesheet.sklad={sklad} 
        and jour_timesheet.otdel={otdel}
        and table_timesheet.employee={employee}
        and period_regist>='{start}' and period_regist<='{end}'
    """.format(sklad=sklad, otdel=otdel, employee=employee,
    start=start_date, end=end_date)
    # print sql
    rows = item.task.execute_select(sql)
    result = False
    for _ud, in rows:
        result=True
        break
    # print 'get_last_grafik', result 
    return result
    
    
import sys
import datetime
from calendar import monthrange, mdays
from utils.local_debug import runtime
from dateutil.relativedelta import relativedelta

def server_get_time(item, hours, lunch):
    # print 'hours', hours, 'lunch', lunch
    sys.stdout.flush()
    _hours = str(hours).split('.')
    h, m = 00, 00
    if len(_hours) > 1:
        h = int(_hours[0])
        m = int(_hours[1])
    else:
        h = hours
        
    h = '{:02}'.format(int(h))
    m = '{:<02}'.format(int(m))
    now = '{} {}:{}:00'.format(datetime.datetime.now().date(), h, m)
    now = datetime.datetime.strptime(now,'%Y-%m-%d %H:%M:%S')
    result = now-datetime.timedelta(minutes = lunch)
    return result.strftime('%H.%M')

def get_data(item, next_date, sklad_id, otdel, employee, dolgnost):
    field = """day_g{}, day{}, spr_kod_sheets.kod_text""".format(next_date.day, next_date.day)

    period_regist = '%s-%s-01' % (next_date.year, next_date.month)
    
    sql = """select %s
        from sklad_jour_timesheet j
        left join sklad_table_timesheet t on t.owner_rec_id=j.id
        left join sklad_spr_kod_sheets spr_kod_sheets on spr_kod_sheets.id=t.kod_sheet%s
        where j.deleted=0
        and j.sklad = %s 
        and j.otdel=%s
        and j.period_regist='%s'
        and t.employee=%s 
        and t.dolgnost = %s
        
        """ % (field, next_date.day, sklad_id, otdel, period_regist, employee, dolgnost)
    # print sql
    rows = item.task.execute_select(sql)
    result = []
    for day_g, day, sheets in rows:
        if day_g == None:
            day_g = '0.00'

        if day == None:
             day = '0.00'
             
        # print 'day_g', day_g, 'day', day, 'sheets', sheets
        sys.stdout.flush()            
        result = {'day_g': str(day_g), 'day': str(day), 'sheets':sheets}
    # print result
    return result
    
# @runtime
def following_calendar(item, date, weekday_name, sklad_id, otdel, employee, dolgnost):
    # print 'previous_calendar', date
    sys.stdout.flush()
    kol_day = mdays[date.month]#кол-во дней в месяце    
    dd = datetime.datetime.strptime('%s-%s-%s' % (date.year, date.month, kol_day),'%Y-%m-%d')
    next_date = dd
    
    weekdays_dict = {}
    while True:
        next_date = next_date + datetime.timedelta(days=1)
        index_weekday = next_date.weekday()#номер дня недели
        
        rest_data = {}
        if employee:
            rest_data = get_data(item, next_date, sklad_id, otdel, employee, dolgnost)
        
        weekdays_dict[index_weekday] = {'day': next_date.day, 'data': rest_data}
        
        if index_weekday == 6:
            break
    return weekdays_dict
    
# @runtime
def previous_calendar(item, date, weekday_name, sklad_id, otdel, employee, dolgnost):
    # print 'previous_calendar', date
    # sys.stdout.flush()
    next_date = date
    
    weekdays_dict = {}
    while True:
        next_date = next_date - datetime.timedelta(days=1)
        index_weekday = next_date.weekday()#номер дня недели
        
        rest_data = {}
        if employee:
            rest_data = get_data(item, next_date, sklad_id, otdel, employee, dolgnost)
        
        weekdays_dict[index_weekday] = {'day': next_date.day, 'data': rest_data}
        
        if index_weekday == 0:
            break
    return weekdays_dict


def get_sheets_name(item):
    sql = """select id, kod_text from sklad_spr_kod_sheets where deleted=0 """
    rows = item.task.execute_select(sql)
    result = {}
    for rec in rows:
        result[rec[0]] = rec[1]
    return result 

@runtime    
def get_data_calendar(item, id_calendar):
    fields = []
    for i in range(1, 32):
        fields.append('day_g%s' % i)
        fields.append('day%s' % i)
        # fields.append('kod_sheet%s' % i)
    
    field = ', '.join(fields)
    
    sql = """select %s from sklad_table_timesheet where id=%s""" % (field, id_calendar)
    # print sql
    rows = item.task.execute_select(sql)
    result = {}
    # sheets_name = get_sheets_name(item)
    # print 'sheets_name', sheets_name
    status_data_calendar = 0
    for rec in rows:
        for ind, val in enumerate(fields):
            result[val] = rec[ind]
            # if rec[ind] == 0:
            #     result[val] = ''
            status_data_calendar = 1
            # if val.find('kod_sheet')>=0 and rec[ind] != None:
            #     print 'rec[ind]', rec[ind]
            #     result[val] = sheets_name[rec[ind]]
    return result, status_data_calendar

@runtime
def server_generate_calendar(item, params):
    # print 'value', value
    value =  params['period_regist']
    sklad_id = params['sklad']
    employee = params['employee']
    dolgnost = params['dolgnost']
    otdel = params['otdel']
    
    id_calendar = params.get('id_calendar')
    data_calendar = None
    status_data_calendar = 0
    if id_calendar != None and id_calendar>0:
        data_calendar, status_data_calendar = get_data_calendar(item, id_calendar)
    
    
    sys.stdout.flush()
    now_date = datetime.datetime.strptime(value,'%Y-%m-%d')

    weekday_name = ['Пн', 'ВТ', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

    res_previous_calendar = previous_calendar(item, now_date, weekday_name, sklad_id, otdel, employee, dolgnost)
    res_following_calendar = following_calendar(item, now_date, weekday_name, sklad_id, otdel, employee, dolgnost)

    year = now_date.year
    month = now_date.month
    # print 'month', month
    last_day = monthrange(year, month)[1]#последний день месяца
    # print 'last_day', last_day
    # sys.stdout.flush()
    weekdays_dict  = {}
    data = []
    index_first_day = 0
    

    for i in range(last_day):
        day = i+1
        tmp_day = day

        if len(str(day)) == 1:
            tmp_day = '0%s' % str(i+1)

        days = datetime.datetime.strptime('%s-%s-%s' % (year, month, tmp_day),'%Y-%m-%d')
        index_weekday = days.weekday()#номер дня недели
        week = weekday_name[index_weekday]#название дня недели
        
        if day == 1:
            index_first_day = index_weekday -1
        if weekdays_dict.get(index_weekday, False) == False:
            weekdays_dict[index_weekday] = []

        data = weekdays_dict[index_weekday]
        data.append(['day%s' % day, 'day_g%s' % day])
        weekdays_dict[index_weekday] = data


    maxx = 0
    for key, val in weekdays_dict.iteritems():
        if index_first_day >= 0:
            # print 'insert', key, val
            weekdays_dict[key].insert(0, ['None', 'None'])
            index_first_day -= 1
        else:
            if len(weekdays_dict[key]) < 6:
                append = True
                if month == 2:
                    for v in val:
                        # print 'v', v
                        if v[0].find('29') >= 0:
                            append = False
                        else:
                            append = True
                if append:
                    weekdays_dict[key].append(['None', 'None'])
        
        if key == 0:
            maxx = len(weekdays_dict[key])

    for key, val in weekdays_dict.iteritems():        
        if maxx > len(weekdays_dict[key]):
            s = maxx - len(weekdays_dict[key])
            while s>0:
                weekdays_dict[key].append(['None', 'None'])
                s-=1        

    hourse = get_hourse(item, sklad_id)
    hourse_work_value, not_work_apteka = time_hourse_sklad(item, hourse['hours'], value)

    result = {'weekdays_dict': weekdays_dict, 
                'hourse': hourse, 
                'hourse_work_value': hourse_work_value,#часы работы аптеки по дням неделям
                'previous_calendar':res_previous_calendar, 
                'following_calendar': res_following_calendar,
                'data_calendar': [data_calendar, status_data_calendar]
    }
    return result

@runtime
def get_hourse(item, sklad_id):
    spr_sklad = item.task.spr_sklad.copy()
    spr_sklad.set_where(id=sklad_id)
    spr_sklad.open()

    result = [
        {'value': spr_sklad.hours_1.value, 'disabled': spr_sklad.day_1.value},
        {'value': spr_sklad.hours_2.value, 'disabled': spr_sklad.day_2.value}, 
        {'value': spr_sklad.hours_3.value, 'disabled': spr_sklad.day_3.value},
        {'value': spr_sklad.hours_4.value, 'disabled': spr_sklad.day_4.value},
        {'value': spr_sklad.hours_5.value, 'disabled': spr_sklad.day_5.value},
        {'value': spr_sklad.hours_6.value, 'disabled': spr_sklad.day_6.value},
        {'value': spr_sklad.hours_7.value, 'disabled': spr_sklad.day_7.value}
    ]
    return {'hours': result, 'full_time': spr_sklad.full_time.value};

    
def get_grafik(value):
    work = 5
    relax = 2
    if value == 1:
        work = 2
    if value == 3:
        work=6
        relax = 1
    return work, relax

def get_lastworkday(item, period_regist, days, id_sklad, id_employee, owner_id, dolgnost, id_otdel):
    # print 'get_lastworkday', 'period_regist', period_regist
    # print days
    content = []
    jour_timesheet = item.task.jour_timesheet.copy()
    jour_timesheet.set_where(sklad=id_sklad, otdel=id_otdel)
    jour_timesheet.set_order_by('-period_regist')
    jour_timesheet.open()
    # print 'jour_timesheet', jour_timesheet.record_count()
    fields = []
    for i in range(1, 32):
        fields.append('day_g%s' % i)

    # print fields
    fields.reverse()
    # print fields

    if jour_timesheet.record_count() > 0:
        for jour in jour_timesheet:
            if jour.id.value == owner_id:
                continue
            # print 'jour_timesheet', jour_timesheet.record_count()
            # print 'owner_id', owner_id, 'jour_timesheet.id', jour_timesheet.id.value
            table_timesheet = item.task.table_timesheet.copy()
            table_timesheet.set_where(employee=id_employee, owner_rec_id=jour.id.value, dolgnost=dolgnost,
            dop_tabel=False)
            table_timesheet.set_order_by('-id')
            table_timesheet.open()
    
            period_regist = str(jour_timesheet.period_regist.value)
            # print 'period_regist', period_regist
            # print 'table_timesheet',table_timesheet.record_count()
            
            breaks = False
            count_ = 0

            for rec in table_timesheet:
                breaks = False
                for field in fields:
                    field_value = rec.field_by_name(field).value
                    if field_value>0:
                        # print 'field', field
                        sys.stdout.flush()
                        ind_day = field.split('day_g')[1]
                        content.append([ind_day, field_value])

                        prev_day = int(ind_day) - 1
                        prev_field_value = rec.field_by_name('day_g%s' % prev_day).value
                        if prev_field_value>0:
                            content.append(['%s' % prev_day, prev_field_value])
                        breaks = True
                        break

                if breaks:
                    # print 'rec', rec.id.value
                    sys.stdout.flush()
                    break
            if breaks:
                # print 'count_', count_
                sys.stdout.flush()
                break

    # print 11, days
    # print 111, content
    one_day_work = True#сколько смент отработал: True - одна смена, False - больше одной смены 
    # print content
    if len(content) > 0:
        if len(content) >= 2:
            maxx = [0, 0]
            one_day_work = False
            for r in content:
                if r[0] >= maxx[0]:
                    maxx = r
            content = [maxx]

        days = content
        # print 22, days
    

    year, month, day = period_regist.split('-')
    result = None
    for day in days:
        if day[1] != 0:
            result = day[0]

    if result:
        result = '%s-%s-%s' % (year, month, result)
    return (result, one_day_work)
    

def get_work_value(value, count_work, count_relax, relax):
    if count_work < relax:
        count_work += 1
    elif count_relax < relax:
        count_relax += 1
        value = 0

    if count_relax == relax:
        count_relax = 0
        count_work = 0
    return (value, count_work, count_relax)


def grafik_two_two(item, params):#график работы 2*2
    print 'grafik_two_two'
    sys.stdout.flush()
    spr_params = item.task.spr_params.copy()
    spr_params.open()
    
    days = params['days']
    period_regist = params['period_regist']
    relax = params['relax']
    hourse_value = params['hourse_value']
    not_work_apteka = params['not_work_apteka']
    hourse_work = params['hourse_work']
    sklad = params['sklad']
    employee = params['employee']
    owner_id = params['owner_id']
    dolgnost = params['dolgnost']
    id_otdel = params['otdel']
    # lunch = params['lunch']

    day_select = params.get('day_select', 0)
    if day_select == None: day_select=0
    # print 'day_select', day_select
    sys.stdout.flush()
    result = {'status':0, 'content':[]}
    content = []
    
    weekday_name = ['Пн', 'ВТ', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
    dd = datetime.datetime.strptime(period_regist,'%Y-%m-%d')
    count_work = 2
    count_relax = 0
    if int(day_select) == 0:
        last_workday, one_day_work = get_lastworkday(item, period_regist, days, sklad, \
                    employee, owner_id, dolgnost, id_otdel)
        print 'last_workday', last_workday
        sys.stdout.flush()
        if last_workday == None:
            result = {'status':1, 'content':content}
            return result
    
        year, month, dday = period_regist.split('-')
        # print 'one_day_work', one_day_work
        data_dop = []
        if one_day_work:
            tmp_date = datetime.datetime.strptime(last_workday,'%Y-%m-%d')
            print 'tmp_date', tmp_date
            sys.stdout.flush()
            while True:
                value = hourse_value
                # if lunch:
                #     value = server_get_time(item, hourse_value, lunch)
                
                tmp_date = tmp_date + datetime.timedelta(days=1)
                index_week = tmp_date.weekday()
    
                # if hourse_work.get(index_week, None):
                #     if value > hourse_work[index_week]:
                #         value = hourse_work[index_week]

                if hourse_work.get(index_week, None):
                    if float(value) > float(hourse_work[index_week]):
                        # print 'value', value, 'hourse_work[index_week]', hourse_work[index_week]
                        value = float(hourse_work[index_week])
                        # if lunch:
                        #     value = float(server_get_time(item, float(hourse_work[index_week]), lunch))
                        
                if index_week in not_work_apteka:
                    value = 0
                    
                value = get_value_grafik_change(item, value, tmp_date, day_select)
                
                data_dop = [tmp_date.day, weekday_name[index_week], value]
                # print 'dop', data_dop[0], '-', data_dop[1], '-', data_dop[2]
                content.append(data_dop)
    
                if not index_week in not_work_apteka:
                    break
            last_workday = str(tmp_date.date())
    
        # print 'last_workday', last_workday
        start_date = last_workday
        start_date = datetime.datetime.strptime(start_date,'%Y-%m-%d')
    else:
        start_date = datetime.datetime.strptime('%s-%s-%s' % (dd.year, dd.month, day_select),'%Y-%m-%d')-datetime.timedelta(days=1)
        count_work = 0

    next_date = datetime.datetime.strptime(str(start_date).split(' ')[0],'%Y-%m-%d')

    kol_day = mdays[dd.month]
    # print 'dd.month', dd.month
    last_day = monthrange(dd.year, dd.month)[1]#последний день месяца
    print 'last_day', last_day
    if kol_day == 28 and last_day == 29:
        kol_day = 29

    dd = datetime.datetime.strptime('%s-%s-%s' % (dd.year, dd.month, kol_day),'%Y-%m-%d')

     
    # print 'kol_day', kol_day
    print 'dd', dd
    print 'next_date', next_date
    sys.stdout.flush()
    print '---content', content
    sys.stdout.flush()
    count_value = 0

    while True:
        value = hourse_value
        # if lunch:
        #     value = server_get_time(item, hourse_value, lunch)        
        # print 'next_date', type(next_date), next_date
        next_date = next_date + datetime.timedelta(days=1)
        index_week =  next_date.weekday()#номер дня недели
        # print index_week, 'next_date', next_date
        now_work = ''
        if index_week in not_work_apteka:
            now_work = '*'
            value = 0
        else:
            value, count_work, count_relax = get_work_value(value, count_work, count_relax, 2)

        if value:
            count_value += 1
        # if hourse_work.get(index_week, None):
        #     if value > hourse_work[index_week]:
        #         value = hourse_work[index_week]

        if hourse_work.get(index_week, None):
            if float(value) > float(hourse_work[index_week]):
                # print 'value', value, 'hourse_work[index_week]', hourse_work[index_week]
                value = float(hourse_work[index_week])
                # if lunch:
                #     value = float(server_get_time(item, float(hourse_work[index_week]), lunch))
        if dd.month == next_date.month:
            data = [next_date.day, weekday_name[index_week], value]
            content.append(data)
        
        # if spr_params.kod_organiz.value == 40035:
        #     if count_value == 15 and last_day == 31:
        #         break
        print '--', dd, next_date
        sys.stdout.flush()
        if dd == next_date:
            break

    print 'content', content
    result = {'status':0, 'content':content}
    return result

def get_not_work(item, year, month):
    sql = """select d_day, type_day 
        from sklad_produc_calendar
        where deleted=0 and d_year={} and d_month={}""".format(year, month)
    rows = item.task.execute_select(sql)
    result = {}
    for day, type_day in rows:
        if type_day >= 1:
            result[day] = type_day
    return result
        

def get_value_grafik_change(item, value, next_date, day_select):
    if day_select != None:
        if int(next_date.day) < int(day_select):
            value = 0            
    return value 

def grafik_five_two(item, period_regist, hourse_value, hourse_work, lunch=None, day_select=None):#график работы 5*2
    # print 'grafik_five_two', hourse_value, hourse_work
    print 'grafik_five_two'
    sys.stdout.flush()
    weekday_name = ['Пн', 'ВТ', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
    
    dd = datetime.datetime.strptime(period_regist,'%Y-%m-%d')
    print 'dd', dd
    tmp_dd = dd + relativedelta(months=1)
    tmp_dd = '%s-%s-01' % (tmp_dd.year, tmp_dd.month)
    tmp_dd = datetime.datetime.strptime(str(tmp_dd),'%Y-%m-%d') -  datetime.timedelta(days=1)
    kol_day = tmp_dd.day#кол-во дней в месяце
    print 'kol_day', kol_day
    sys.stdout.flush()
    # kol_day = mdays[dd.month]#кол-во дней в месяце
    
    year, month, dday = period_regist.split('-')
    start_month = '%s-%s-01' % (year, month)
    start_month = datetime.datetime.strptime(start_month, '%Y-%m-%d')    
    
    start_week = start_month
    next_date = start_month
    
    
    index_week =  next_date.weekday()#номер дня недели
    if index_week != 0:
        while True:
            next_date = next_date - datetime.timedelta(days=1)
            index_week =  next_date.weekday()#номер дня недели
            if index_week == 0:
                start_week = next_date
                break

    print 'start_week', start_week, weekday_name[start_week.weekday()]
    # print 'start_month', start_month, weekday_name[start_month.weekday()], start_month.weekday()
    not_work = get_not_work(item, year, month)

    count_work = 1
    count_relax = 2
    next_date = start_week
    content = []
    print 'start_month.weekday()', start_month.weekday()
    sys.stdout.flush()
    count = 0 - start_month.weekday()
    
        
    while True:
        value = hourse_value
        # if lunch:
        #     value = float(server_get_time(item, hourse_value, lunch))
        next_date = next_date + datetime.timedelta(days=1)
        index_week =  next_date.weekday()#номер дня недели
        
        # print 'value', value
        # print 'hourse_work[index_week]', hourse_work[index_week]
        # sys.stdout.flush()
        if hourse_work.get(index_week, None):
            if float(value) > float(hourse_work[index_week]):
                value = float(hourse_work[index_week])
                # print 'value', value, 'hourse_work[index_week]', hourse_work[index_week]
                # if lunch:
                #     value = float(server_get_time(item, float(hourse_work[index_week]), lunch))

        if index_week in [5, 6]:
            if next_date.day in not_work:
                value = 0
            # value = 0
        
        value = get_value_grafik_change(item, value, next_date, day_select)


        count += 1
        if count == 0: count = 1
        
        if count >= 0:
            data = [next_date.day, weekday_name[index_week], value]
            print 'data', data
            sys.stdout.flush()
            content.append(data)        
            
        
        if count > 0 and count % kol_day == 0:
            print count
            sys.stdout.flush()
            break
    
    # print 'done'
    result = {'status': 0, 'content':content, 'not_work':not_work}
    return result
        

def grafik_six_one(item, period_regist, hourse_value, hourse_work, day_select=None):#график работы 6*1
    print 'grafik_six_one'
    sys.stdout.flush()
    weekday_name = ['Пн', 'ВТ', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
    
    # dd = datetime.datetime.strptime(period_regist,'%Y-%m-%d')
    dd = datetime.datetime.strptime(period_regist,'%Y-%m-%d')
    print 'dd', dd
    tmp_dd = dd + relativedelta(months=1)
    tmp_dd = '%s-%s-01' % (tmp_dd.year, tmp_dd.month)
    tmp_dd = datetime.datetime.strptime(str(tmp_dd),'%Y-%m-%d') -  datetime.timedelta(days=1)
    kol_day = tmp_dd.day#кол-во дней в месяце
    print 'kol_day', kol_day    
    sys.stdout.flush()
    # kol_day = mdays[dd.month]#кол-во дней в месяце
    
    year, month, dday = period_regist.split('-')
    start_month = '%s-%s-01' % (year, month)
    start_month = datetime.datetime.strptime(start_month, '%Y-%m-%d')    
    
    start_week = start_month
    next_date = start_month 
    
    index_week =  next_date.weekday()#номер дня недели
    if index_week != 0:
        while True:
            next_date = next_date - datetime.timedelta(days=1)
            index_week =  next_date.weekday()#номер дня недели
            if index_week == 0:
                start_week = next_date
                break

    # print 'start_week', start_week, weekday_name[start_week.weekday()]
    # print 'start_month', start_month, weekday_name[start_month.weekday()], start_month.weekday()

    next_date = start_week
    
    content = []
    count = 0 - start_month.weekday()
    print 'start_month', start_month.weekday()
    print 'count start', count
    sys.stdout.flush()
    
    while True:
        value = hourse_value
        # if lunch:
        #     value = float(server_get_time(item, hourse_value, lunch))

        next_date = next_date + datetime.timedelta(days=1)
        index_week =  next_date.weekday()#номер дня недели

        # if hourse_work.get(index_week, None):
        #     if value > hourse_work[index_week]:
        #         value = hourse_work[index_week]

        if hourse_work.get(index_week, None):
            if float(value) > float(hourse_work[index_week]):
                # print 'value', value, 'hourse_work[index_week]', hourse_work[index_week]
                value = float(hourse_work[index_week])
                # if lunch:
                #     value = float(server_get_time(item, float(hourse_work[index_week]), lunch))

        if index_week in [6]:
            value = 0
            
        # print data
        count += 1
        if count == 0: count = 1
        # print 'count', count
        
        value = get_value_grafik_change(item, value, next_date, day_select)

        if count >= 0:
            data = [next_date.day, weekday_name[index_week], value]
            # print data[0], '-', data[1], '-', data[2]
            content.append(data)        
        
        if count > 0 and count % kol_day == 0:
            print '- count', count
            sys.stdout.flush()
            break
    
    # print 'done'
    result = {'status': 0, 'content':content}
    return result

def grafik_seven_zero(item, params, hourse_work, day_select=None):#график работы 7*7
    print 'grafik_seven_zero'
    sys.stdout.flush()
    days = params['days']
    period_regist = params['period_regist']
    hourse_value = params['hourse_value']
    sklad = params['sklad']
    employee = params['employee']
    owner_id = params['owner_id']
    dolgnost = params['dolgnost']
    id_otdel = params['otdel']
    
    weekday_name = ['Пн', 'ВТ', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

    dd = datetime.datetime.strptime(period_regist,'%Y-%m-%d')
    kol_day = mdays[dd.month]#кол-во дней в месяце

    dd = datetime.datetime.strptime('%s-%s-%s' % (dd.year, dd.month, kol_day),'%Y-%m-%d')
    
    year, month, dday = period_regist.split('-')
    start_month = '%s-%s-01' % (year, month)
    start_month = datetime.datetime.strptime(start_month, '%Y-%m-%d')    
    
    start_week = start_month
    next_date = start_month

    # print
    # print 'next_date', next_date
    index_week =  next_date.weekday()#номер дня недели
    if index_week != 0:
        while True:
            next_date = next_date - datetime.timedelta(days=1)
            index_week =  next_date.weekday()#номер дня недели
            if index_week == 0:
                start_week = next_date
                break

    print 'start_week', start_week, weekday_name[start_week.weekday()]
    print 'start_month', start_month, weekday_name[start_month.weekday()], start_month.weekday()
    sys.stdout.flush()
    next_date = start_week
    content = []
    first = False
    while True:
        value = hourse_value
        # if lunch:
        #     value = float(server_get_time(item, hourse_value, lunch))
        if first:        
            next_date = next_date + datetime.timedelta(days=1)
        first = True
        index_week =  next_date.weekday()#номер дня недели

        # if hourse_work.get(index_week, None):
        #     if value > hourse_work[index_week]:
        #         value = hourse_work[index_week]

        if hourse_work.get(index_week, None):
            if float(value) > float(hourse_work[index_week]):
                value = float(hourse_work[index_week])
                # if lunch:
                #     print 'value', value
                #     value = float(server_get_time(item, float(value), lunch))
        
        value = get_value_grafik_change(item, value, next_date, day_select)
                        
        data = [next_date.day, weekday_name[index_week], value]
        # print next_date, '\t', data[0], '-', data[1], '-', data[2]
        content.append(data)        
        
        if dd == next_date:
            # print 'break'
            break
    
    # print 'done'
    result = {'status': 0, 'content':content}
    return result

# @runtime
def get_kod_sheets_not_work(item, not_work_apteka, period_regist, grafik):
    spr_params = item.task.spr_params.copy()
    spr_params.open()

    sql = """select id, kod_text from sklad_spr_kod_sheets where kod_int='01'"""
    rows = item.task.execute_select(sql)
    id_sheets = {'id':0, 'text': ''}
    for _id, kod_text in rows:
        id_sheets = {'id':_id, 'text': kod_text}
    
    result = []
    if not spr_params.kod_sheets.value:
        return result
        
    dd = datetime.datetime.strptime(period_regist,'%Y-%m-%d')
    next_date = dd
    kol_day = mdays[dd.month]
    dd = datetime.datetime.strptime('%s-%s-%s' % (dd.year, dd.month, kol_day),'%Y-%m-%d')

    exist_day = []
    while True:
        next_date = next_date + datetime.timedelta(days=1)
        index_week =  next_date.weekday()#номер дня недели
        # print 'next_date', next_date, index_week
        # sys.stdout.flush()
        
        if index_week in not_work_apteka:
            result.append(['kod_sheet%s' % next_date.day, spr_params.kod_sheets.value, spr_params.kod_sheets.display_text])
            exist_day.append(next_date.day)

        if dd == next_date:
            break    

    for rec in grafik:
        day = rec[0]
        val = rec[0]
        # print day, val
        if not day in exist_day:
            exist_day.append(day)
            if val > 0:
                result.append(['kod_sheet%s' % day, id_sheets['id'], id_sheets['text']])
            else:
                result.append(['kod_sheet%s' % day, spr_params.kod_sheets.value, spr_params.kod_sheets.display_text])
    for i in range(1,32):
        if not i in exist_day:
            result.append(['kod_sheet%s' % i, spr_params.kod_sheets.value, spr_params.kod_sheets.display_text])
    
    return result

# @runtime
def time_hourse_sklad(item, res_hourse, period_regist):
    hourse_work = {}
    not_work_apteka = []
    for indx, hourse in enumerate(res_hourse):
        # print 'hourse', hourse
        if hourse['disabled'] == False:
            not_work_apteka.append(indx)
        else:
            time_split = hourse['value'].split('-')
            if len(time_split) == 2:
                nach_time = datetime.datetime.strptime('%s %s' % (period_regist, time_split[0]), '%Y-%m-%d %H:%M')
                kon_time  = datetime.datetime.strptime('%s %s' % (period_regist, time_split[1]), '%Y-%m-%d %H:%M')
                # print 'nach_time', nach_time, 'kon_time', kon_time
                delta = str(kon_time - nach_time).split(':')
                # print 'delta', delta
                hourse_work[indx] = float('%s.%s' % (delta[0], delta[1]))
    return hourse_work, not_work_apteka

def reset_day_g(item, id_rec):
    fields = []
    for i in range(1, 32):
        fields.append('day_g{}=null'.format(i))
    sql = """update sklad_table_timesheet set {} where id={}""".format(','.join(fields), id_rec)
    item.task.execute(sql)
    
    
def get_time_hourse(item, sklad, period_regist, _day):
    
    
    period_regist_list = period_regist.split('-')
    # datetime.datetime.strptime(date_file,'%Y-%m-%d %H:%M:%S').date()
    
    today = datetime.datetime.strptime('%s-%s-%s 00:00:00' % (str(period_regist_list[0]), int(period_regist_list[1]), int(_day)), '%Y-%m-%d %H:%M:%S').date()
    weekday = today.weekday()
    
    print 'sklad', sklad, 'period_regist', period_regist,  'weekday', weekday
    sys.stdout.flush()
    
    res_hourse = get_hourse(item, sklad)['hours']
    not_work_apteka = []#индексы не рабочик дней недель аптеки
    print 'res_hourse',res_hourse
    sys.stdout.flush()
    hourse_work, not_work_apteka = time_hourse_sklad(item, res_hourse, period_regist)
    print 'not_work_apteka', not_work_apteka
    print 'hourse_work', hourse_work
    sys.stdout.flush()
    return hourse_work[weekday]
    

def update_grafik_employee(item, id_employee, grafik):
    sql = """update sklad_spr_employees set grafik={} where id = {}""".format(grafik, id_employee)
    item.task.execute(sql)

def set_holiday_period(item, params, res_sheets):
    print 'set_holiday_period'
    sys.stdout.flush()
    
    result = res_sheets
    stary_day, end_day = params.get('holiday_period', [0, 0])
    
    if stary_day<>0 and end_day<>0:
        spr_kod_sheets = item.task.spr_kod_sheets.copy();
        spr_kod_sheets.set_where(kod_text='ОТ');
        spr_kod_sheets.open();        
        if spr_kod_sheets.record_count():
            for i in range(stary_day, end_day+1):
                fields = 'kod_sheet%s' % i
                for indx, value in enumerate(res_sheets):
                    if value[0] == fields:
                        result[indx][1] = spr_kod_sheets.id.value
                        result[indx][2] = spr_kod_sheets.kod_text.value
    return result
    

def reset_hourse_holiday(params, result):#сбросить часы графика, если отпуск
    stary_day, end_day = params.get('holiday_period', [0, 0])        
    if stary_day != None and end_day != None:
        if stary_day != 0 and end_day != 0:
            new_content = []
            for rec in result['content']:
                print 'stary_day', stary_day,  'end_day', end_day
                sys.stdout.flush()
                holiday_period = range(stary_day, end_day+1)
                new_rec = rec
                if rec[0] in holiday_period:
                    new_rec[2]=0
                new_content.append(new_rec)
            result['content'] = new_content
        sys.stdout.flush()
    return result
    
@runtime
def server_geneare_grafik(item, params):
    
    print 'server_geneare_grafik'
    print 'params', params
    sys.stdout.flush()
    grafik = params['grafik']
    period_regist = params['period_regist']
    days = params['days']
    now_date = params['now_date']
    sklad = params['sklad']
    hourse_value = params['hourse_value']
    employee = params['employee']
    owner_id = params['owner_id']
    dolgnost = params['dolgnost']
    # lunch = params['lunch']
    id_rec = params['id_rec']
    
    copy_table = params.get('copy_table', False)
    
    update_grafik_employee(item, employee, grafik)

    
    day_select = params.get('day_select', 0)

    work, relax = get_grafik(grafik)
    res_hourse = get_hourse(item, sklad)['hours']
    not_work_apteka = []#индексы не рабочик дней недель аптеки
    
    hourse_work, not_work_apteka = time_hourse_sklad(item, res_hourse, period_regist)

    if len(not_work_apteka) == 2:
        work, relax = 5, 2

    # res_sheets, id_sheets = get_kod_sheets_not_work(item, not_work_apteka, period_regist)

    result = {'status': 0, 'content':[], 'sheets':[]}
    if grafik == 1:
        param = {
            'days': days, 'period_regist': period_regist, 
            'work': work, 'relax': relax,
            'hourse_value': hourse_value, 
            'not_work_apteka': not_work_apteka, 
            'hourse_work':hourse_work,
            'employee': employee,
            'sklad': sklad,
            'owner_id': owner_id,
            'dolgnost':dolgnost,
            'otdel': params['otdel'],
            'day_select': day_select,
            # 'lunch':lunch
        }
        res = grafik_two_two(item, param)
        result.update(res)
        
    if grafik in [2, 5, 6]:
        res = grafik_five_two(item, period_regist, hourse_value, hourse_work, day_select=day_select)
        result.update(res)

    if grafik == 3:
        res = grafik_six_one(item, period_regist, hourse_value, hourse_work, day_select=day_select)
        result.update(res)

    if grafik == 4:    
        res = grafik_seven_zero(item, params, hourse_work, day_select=day_select)
        result.update(res)

    reset_day_g(item, id_rec)#очищаем график рабочего времени        
    
    res_sheets = get_kod_sheets_not_work(item, not_work_apteka, period_regist, result['content'])
    
    #2023-11-20 1639 - убрал подсчет отпуска. и на клиенте убрал поля выбора отпуска
    #begin
    # res_sheets = set_holiday_period(item, params, res_sheets)
    #end
    
    # print '\nres_sheets', res_sheets
    print '\nresult', result
    sys.stdout.flush()
    result['sheets'] = res_sheets
    result['grafik'] = grafik
    
    if grafik <> 1:#2/2
        result.update(reset_hourse_holiday(params, result))
    
    if copy_table:
        spr_params = item.task.spr_params.copy()
        spr_params.open()
        value = result['content']
        sheets_value = result['sheets']
        fields = []
        sheets_value_vihodnoy = {}
        for rec in value:
            field_name = 'day_g{}'.format(rec[0]);
            # print field_name, rec[2]
            fields.append('{}={}'.format(field_name, rec[2]))
            if rec[2] == 0:
                sheets_value_vihodnoy[int(rec[0])] = spr_params.kod_sheets.value
            
        for rec in sheets_value:
            
            num = rec[0].split('kod_sheet')[1]
            val = sheets_value_vihodnoy.get(int(num), rec[1])
            
            fields.append('{}={}'.format(rec[0], val))
            
        # result.append(['kod_sheet%s' % next_date.day, id_sheets['id'], id_sheets['text']])            
        fields.insert(0, 'grafik=%s' % grafik)
        sql = """update sklad_table_timesheet set {} where id={}""".format(', '.join(fields), id_rec)
        print 'sql', sql
        item.task.execute(sql)

    
    return result




def locate_records_grafik(item, params):
    print 'locate_records_grafik'
    print 'params', params
    sys.stdout.flush()
    table_timesheet = item.task.table_timesheet.copy()
    table_timesheet.set_where(employee=params['employee'], #dolgnost=params['dolgnost'], 
            owner_rec_id=params['owner_rec_id'])
    table_timesheet.open()
    print 'table_timesheet', table_timesheet.record_count()
    sys.stdout.flush()
    result = False
    for rec in  table_timesheet:
        # print 'rec.id.value', rec.id.value
        result = True
    return result
    
def server_fill_full_tabel(item, id_rec):
    print 'server_fill_full_tabel'
    sys.stdout.flush()
    fileds_day_graf = []
    fileds_day_tabel = []
    for i in range(1, 32):
        fileds_day_graf.append('day_g{}'.format(i))
        fileds_day_tabel.append('day{}'.format(i))
    
    records = []
    sql = """select {} from sklad_table_timesheet where id={}""".format(', '.join(fileds_day_graf), id_rec)
    rows = item.task.execute_select(sql)
    for rec in rows:
        records = rec
            
    sql = """select {} from sklad_table_timesheet where id={}""".format(', '.join(fileds_day_tabel), id_rec)
    rows = item.task.execute_select(sql)
    fields_update = []
    
    for rec in rows:
        for ind, val in enumerate(rec):
            if not val:
                val = 'null'
            fields_update.append('{}={}'.format(fileds_day_tabel[ind], records[ind]))    
            
    sql = """update sklad_table_timesheet set {} where id={}""".format(', '.join(fields_update), id_rec)
    print sql
    sql = sql.replace('None', 'null')
    sql = sql.replace('none', 'null')
    item.task.execute(sql)
    
    sql = """select {} from sklad_table_timesheet where id={}""".format(', '.join(fileds_day_tabel), id_rec)
    rows = item.task.execute_select(sql)    
    
    return rows;

def get_produc_calendar(item, value):
    sql = """select period_regist from sklad_jour_timesheet where id=%s""" % value
    rows = item.task.execute_select(sql)
    period_regist = ''
    for _period_regist, in rows:
        period_regist = str(_period_regist)
    print 'get_produc_calendar'
    print 'period_regist', period_regist
    year, month, d = period_regist.split('-')
    if month[0] == '0':
        month = int(month[1])

    type_day = {0: 'Рабочий день',  1: 'Выходной', 2: 'Сокращённый рабочий день'}
    mask = {1:1, 2:3}        

    sql = """select coalesce(type_day, 0), d_day
    from sklad_produc_calendar
    where deleted=0 and d_month={month} and d_year = {year}""".format(month=month,
                year=year)
    print 'sql', sql
    rows = item.task.execute_select(sql)
    result = {}
    status = False
    for type_day, d_day in rows:
        result[d_day] = type_day   
        status = True
        
    return {'result':result, 'status':status}
    
    
def get_last_grafik(item, employee, owner_rec_id):
    # print 'get_last_grafik'
    # print 'employee', employee,  'owner_rec_id', owner_rec_id
    # sys.stdout.flush()
    sql = """select period_regist, sklad, otdel from sklad_jour_timesheet where id={}""".format(owner_rec_id)
    rows = item.task.execute_select(sql)
    end_date, sklad, otdel = None, None, None

    for period_regist, _sklad, _otdel in rows:
        end_date, sklad, otdel = period_regist, _sklad, _otdel

    # print 'end_date', end_date
    # sys.stdout.flush()
    end_date = datetime.datetime.strptime(str(end_date), '%Y-%m-%d').date()
    
    start_date = end_date - relativedelta(months=1)
    end_date = end_date + relativedelta(months=1)
    
    sql = """select jour_timesheet.id 
        from sklad_jour_timesheet as jour_timesheet
        left join sklad_table_timesheet as table_timesheet on table_timesheet.owner_rec_id=jour_timesheet.id
        where jour_timesheet.deleted=0 and jour_timesheet.sklad={sklad} 
        and jour_timesheet.otdel={otdel}
        and table_timesheet.employee={employee}
        and period_regist>='{start}' and period_regist<='{end}'
    """.format(sklad=sklad, otdel=otdel, employee=employee,
    start=start_date, end=end_date)
    # print sql
    rows = item.task.execute_select(sql)
    result = False
    for _ud, in rows:
        result=True
        break
    # print 'get_last_grafik', result 
    return result
    
    