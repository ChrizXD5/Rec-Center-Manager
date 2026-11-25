"""Read-only equipment loan statistics and historical outstanding balances."""
from datetime import datetime, timedelta, timezone, time
from zoneinfo import ZoneInfo
from record_browser import read_connection, RECORDS

EASTERN = ZoneInfo('America/New_York')


def summarize_loans(rows, now, days=30):
    def outstanding_at(at):
        active = [r for r in rows if r['checkout'] <= at
                  and (r['returned'] is None or r['returned'] > at)]
        overdue = [r for r in active if r['due'] < at]
        hours = [(at-r['due']).total_seconds()/3600 for r in overdue]
        return len(active), len(overdue), sum(hours), max(hours, default=0)

    active, overdue, hours, longest = outstanding_at(now)
    today = now.replace(tzinfo=timezone.utc).astimezone(EASTERN).date()
    trend = []
    for offset in range(days-1, -1, -1):
        day = today - timedelta(days=offset)
        at = now if day == today else datetime.combine(
            day+timedelta(days=1), time.min, tzinfo=EASTERN
        ).astimezone(timezone.utc).replace(tzinfo=None)-timedelta(microseconds=1)
        _, n, total_hours, _ = outstanding_at(at)
        trend.append({'Date': day.isoformat(), 'Overdue loans': n,
                      'Total overdue hours': round(total_hours, 2)})
    return {'total': len(rows), 'outstanding': active, 'overdue': overdue,
            'not_due': active-overdue, 'returned': sum(r['returned'] is not None and r['returned']<=now for r in rows),
            'overdue_percent': 100*overdue/active if active else 0,
            'overdue_hours': hours, 'longest_hours': longest,
            'trend': trend, 'as_of': now}


def fetch_loan_statistics(search='', date_bounds=None):
    where, params = [], []
    if search.strip():
        literal = search.strip().replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
        fields = RECORDS['Equipment loans']['search']
        where.append('('+' OR '.join(f'{f} LIKE %s' for f in fields)+')')
        params.extend(['%'+literal+'%']*len(fields))
    if date_bounds:
        where.extend(['l.checkout_time >= %s', 'l.checkout_time < %s'])
        params.extend(date_bounds)
    sql = ('SELECT l.checkout_time AS checkout, l.return_time AS returned, '
           'DATE_ADD(l.checkout_time, INTERVAL e.rentable_length_minutes MINUTE) AS due '
           'FROM '+RECORDS['Equipment loans']['from'])
    if where: sql += ' WHERE '+' AND '.join(where)
    with read_connection() as db:
        c=db.cursor(dictionary=True)
        try:
            c.execute('SELECT UTC_TIMESTAMP() AS now');now=c.fetchone()['now']
            c.execute(sql,tuple(params));rows=c.fetchall()
        finally:
            c.close()
    return summarize_loans(rows,now)
