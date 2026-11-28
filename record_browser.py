"""Read-only record queries for the local Streamlit record browser."""
from contextlib import contextmanager
from pathlib import Path
import logging
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
import mysql.connector
from sshtunnel import SSHTunnelForwarder

RECORDS = {
    'Spaces': {'table': 'Spaces', 'alias': 's',
        'from': 'Spaces s', 'id': 's.space_id', 'search': ['s.space_name', 's.space_type'],
        'select': 's.space_id AS ID, s.space_name AS Space, s.space_type AS Type'},
    'Equipment': {'table': 'Equipment', 'alias': 'e',
        'from': 'Equipment e', 'id': 'e.equipment_id', 'search': ['e.name', 'e.equipment_type'],
        'select': 'e.equipment_id AS ID, e.name AS Equipment, e.equipment_type AS Type, '
                  '(SELECT ec.user_id FROM EquipmentCheckout ec WHERE ec.equipment_id=e.equipment_id AND ec.return_time IS NULL LIMIT 1) AS `User ID`, '
                  '(SELECT u.name FROM EquipmentCheckout ec JOIN Users u ON u.user_id=ec.user_id WHERE ec.equipment_id=e.equipment_id AND ec.return_time IS NULL LIMIT 1) AS `Current borrower`, '
                  'e.rentable_length_minutes AS `Allowed checkout time (minutes)`, e.service_status AS `Service status`, '
                  "CASE WHEN e.service_status='maintenance' THEN 'Maintenance' "
                  "WHEN e.service_status='retired' THEN 'Retired' "
                  "WHEN EXISTS (SELECT 1 FROM EquipmentCheckout ec WHERE ec.equipment_id=e.equipment_id AND ec.return_time IS NULL) "
                  "THEN 'Checked out' ELSE 'Available' END AS Status"},
    'Check-ins': {'table': 'CheckInLog', 'alias': 'v',
        'from': 'CheckInLog v JOIN Users u ON u.user_id=v.user_id', 'id': 'v.log_id',
        'search': ['u.name'], 'open': 'v.checkout_time IS NULL', 'closed': 'v.checkout_time IS NOT NULL',
        'select': 'v.log_id AS ID, v.user_id AS `User ID`, u.name AS Member, '
                  'v.checkin_time AS `Check-in`, v.checkout_time AS `Check-out`, '
                  "CASE WHEN v.checkout_time IS NULL THEN 'Still inside' ELSE 'Checked out' END AS Status"},
    'Equipment loans': {'table': 'EquipmentCheckout', 'alias': 'l',
        'from': 'EquipmentCheckout l JOIN Users u ON u.user_id=l.user_id '
                'JOIN Equipment e ON e.equipment_id=l.equipment_id',
        'id': 'l.checkout_id', 'search': ['u.name', 'e.name', 'e.equipment_type'],
        'open': 'l.return_time IS NULL', 'closed': 'l.return_time IS NOT NULL',
        'overdue': 'l.return_time IS NULL AND DATE_ADD(l.checkout_time, INTERVAL e.rentable_length_minutes MINUTE)<UTC_TIMESTAMP()',
        'select': 'l.checkout_id AS ID, l.user_id AS `User ID`, u.name AS Borrower, '
                  'e.equipment_id AS `Equipment ID`, e.name AS Equipment, '
                  'l.checkout_time AS `Checked out`, '
                  'DATE_ADD(l.checkout_time, INTERVAL e.rentable_length_minutes MINUTE) AS `Due`, '
                  'l.return_time AS Returned, '
                  "CASE WHEN l.return_time IS NOT NULL THEN 'Returned' "
                  "WHEN DATE_ADD(l.checkout_time, INTERVAL e.rentable_length_minutes MINUTE)<UTC_TIMESTAMP() "
                  "THEN 'Overdue' ELSE 'Loaned' END AS Status"},
    'Reservations': {'table': 'Reservations', 'alias': 'r',
        'from': 'Reservations r JOIN Users u ON u.user_id=r.user_id '
                'JOIN Spaces s ON s.space_id=r.space_id',
        'id': 'r.reservation_id', 'search': ['u.name', 's.space_name', 's.space_type'],
        'select': 'r.reservation_id AS ID, r.user_id AS `User ID`, u.name AS Member, '
                  's.space_name AS Space, r.start_time AS Starts, r.end_time AS Ends, '
                  "CASE WHEN r.start_time>UTC_TIMESTAMP() THEN 'Upcoming' "
                  "WHEN r.end_time<=UTC_TIMESTAMP() THEN 'Completed' ELSE 'In progress' END AS Status"},
}


@contextmanager
def read_connection():
    settings = Path(__file__).with_name('databaseConnection.txt').read_text(
        encoding='utf-8-sig').splitlines()
    values = [s.strip() for s in settings]
    if len(values) != 8 or not all(values):
        raise ValueError('Invalid connection settings')
    logger = logging.getLogger('record_browser')
    if not logger.handlers: logger.addHandler(logging.NullHandler())
    logger.propagate = False
    with SSHTunnelForwarder(
        (values[0], int(values[1])), ssh_username=values[2], ssh_password=values[3],
        remote_bind_address=('127.0.0.1', 3306), local_bind_address=('127.0.0.1', 0),
        logger=logger, allow_agent=False, ssh_config_file=None, host_pkey_directories=[]
    ) as tunnel:
        db = mysql.connector.connect(host='127.0.0.1', port=tunnel.local_bind_port,
            user=values[5], password=values[6], database=values[7], connection_timeout=10)
        try:
            db.start_transaction(consistent_snapshot=True, isolation_level='REPEATABLE READ', readonly=True)
            yield db
        finally:
            db.rollback()
            db.close()


def fetch_records(kind, search='', status='All', page=1, page_size=50, date_bounds=None):
    spec = RECORDS[kind]
    where, params = [], []
    if search.strip():
        literal = search.strip().replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
        where.append('(' + ' OR '.join(f'{field} LIKE %s' for field in spec['search']) + ')')
        params.extend(['%' + literal + '%'] * len(spec['search']))
    if status in ('Open', 'Closed', 'Overdue'):
        where.append(spec[status.lower()])
    if kind == 'Equipment loans' and status == 'Loaned':
        where.append('l.return_time IS NULL AND DATE_ADD(l.checkout_time, INTERVAL e.rentable_length_minutes MINUTE)>=UTC_TIMESTAMP()')
    if kind == 'Equipment loans' and status == 'Returned':
        where.append('l.return_time IS NOT NULL')
    if kind == 'Equipment' and status != 'All':
        loan_exists = 'EXISTS (SELECT 1 FROM EquipmentCheckout ec WHERE ec.equipment_id=e.equipment_id AND ec.return_time IS NULL)'
        filters = {
            'Available': "e.service_status='serviceable' AND NOT " + loan_exists,
            'Checked out': "e.service_status='serviceable' AND " + loan_exists,
            'Maintenance': "e.service_status='maintenance'",
            'Retired': "e.service_status='retired'",
        }
        where.append(filters[status])
    if date_bounds is not None:
        date_field = {'Check-ins': 'v.checkin_time', 'Equipment loans': 'l.checkout_time', 'Reservations': 'r.start_time'}[kind]
        where.extend([f'{date_field} >= %s', f'{date_field} < %s'])
        params.extend(date_bounds)
    clause = (' WHERE ' + ' AND '.join(where)) if where else ''
    with read_connection() as db:
        cursor = db.cursor(dictionary=True)
        try:
            totals = {}
            for label, item in RECORDS.items():
                cursor.execute(f"SELECT COUNT(*) AS n FROM `{item['table']}`")
                totals[label] = cursor.fetchone()['n']
            cursor.execute(f"SELECT COUNT(*) AS n FROM {spec['from']}" + clause, tuple(params))
            count = cursor.fetchone()['n']
            pages = max(1, (count + page_size - 1) // page_size)
            effective_page = min(max(1, int(page)), pages)
            cursor.execute(f"SELECT {spec['select']} FROM {spec['from']}" + clause
                + f" ORDER BY {spec['id']} DESC LIMIT %s OFFSET %s",
                tuple(params) + (page_size, (effective_page - 1) * page_size))
            return totals, count, effective_page, pages, cursor.fetchall()
        finally:
            cursor.close()


def fetch_search_options(kind):
    """Offer only resource names/types present in the selected record view."""
    columns = {
        'Spaces': ['s.space_type', 's.space_name'],
        'Equipment': ['e.equipment_type', 'e.name'],
        'Equipment loans': ['e.equipment_type', 'e.name'],
        'Reservations': ['s.space_type', 's.space_name'],
    }.get(kind)
    if columns is None:
        return []
    spec = RECORDS[kind]
    with read_connection() as db:
        cursor = db.cursor()
        try:
            choices = set()
            for field in columns:
                cursor.execute(f"SELECT DISTINCT {field} FROM {spec['from']} WHERE {field} IS NOT NULL")
                choices.update(row[0] for row in cursor.fetchall() if row[0])
            return sorted(choices, key=str.casefold)
        finally:
            cursor.close()


def local_date_bounds(start_date, end_date):
    """Inclusive Eastern calendar dates as half-open UTC datetime bounds."""
    if end_date < start_date:
        raise ValueError('End date must not precede start date')
    eastern = ZoneInfo('America/New_York')
    return tuple(datetime.combine(day, time.min, tzinfo=eastern).astimezone(timezone.utc).replace(tzinfo=None)
                 for day in (start_date, end_date + timedelta(days=1)))
