"""Day board for space reservations, plus an Add Reservation dialog.

The database stores reservation times as naive UTC; everything the person
sees or types here is Akron local time (Eastern), matching the rest of the app.
"""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import altair as alt
import pandas as pd
import streamlit as st

from connections import getConnection
from record_browser import local_date_bounds, read_connection

EASTERN = ZoneInfo('America/New_York')
STATUS_COLORS = {'Upcoming': '#3B82F6', 'In progress': '#EAA400', 'Completed': '#808080'}
STATUS_MARKDOWN = {'Upcoming': 'blue', 'In progress': 'orange', 'Completed': 'gray'}


# --------------------------------------------------------------------------
# Time helpers
# --------------------------------------------------------------------------
def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_utc(day: date, at: time) -> datetime:
    """Eastern wall-clock date + time -> naive UTC datetime for the database."""
    return datetime.combine(day, at, tzinfo=EASTERN).astimezone(timezone.utc).replace(tzinfo=None)


def to_eastern(value: datetime) -> datetime:
    """Naive UTC datetime from the database -> naive Eastern datetime."""
    return value.replace(tzinfo=timezone.utc).astimezone(EASTERN).replace(tzinfo=None)


def fmt_time(value: datetime) -> str:
    return f"{value.hour % 12 or 12}:{value:%M} {'AM' if value.hour < 12 else 'PM'}"


def fmt_span(start: datetime, end: datetime) -> str:
    """'9:00 AM - 10:30 AM', with dates added when the booking crosses midnight."""
    if start.date() == end.date():
        return f'{fmt_time(start)} - {fmt_time(end)}'
    return f'{start:%b %d} {fmt_time(start)} - {end:%b %d} {fmt_time(end)}'


# --------------------------------------------------------------------------
# Data access
# --------------------------------------------------------------------------
@st.cache_data(ttl=300, show_spinner=False)
def load_spaces():
    with read_connection() as db:
        cursor = db.cursor(dictionary=True)
        try:
            cursor.execute('SELECT space_id, space_name, space_type FROM Spaces '
                           'ORDER BY space_type, space_name')
            return cursor.fetchall()
        finally:
            cursor.close()


@st.cache_data(ttl=30, show_spinner=False)
def load_day_reservations(day: date):
    """Every reservation that overlaps the given Eastern calendar day."""
    day_start, day_end = local_date_bounds(day, day)  # naive UTC, half-open
    with read_connection() as db:
        cursor = db.cursor(dictionary=True)
        try:
            cursor.execute(
                'SELECT r.reservation_id, r.user_id, u.name AS member, r.space_id, '
                'r.start_time, r.end_time '
                'FROM Reservations r JOIN Users u ON u.user_id = r.user_id '
                'WHERE r.start_time < %s AND r.end_time > %s '
                'ORDER BY r.start_time, r.reservation_id', (day_end, day_start))
            return cursor.fetchall()
        finally:
            cursor.close()


def _write_db():
    db = getConnection()
    if db is None:
        raise RuntimeError('No database connection')
    db.ping(reconnect=True, attempts=2, delay=1)
    return db


def _overlaps(cursor, space_id, start_utc, end_utc):
    """Bookings of this space that overlap [start, end). Back-to-back bookings are fine."""
    cursor.execute(
        'SELECT r.reservation_id, u.name, r.start_time, r.end_time '
        'FROM Reservations r JOIN Users u ON u.user_id = r.user_id '
        'WHERE r.space_id = %s AND r.start_time < %s AND r.end_time > %s '
        'ORDER BY r.start_time', (space_id, end_utc, start_utc))
    return cursor.fetchall()


def check_availability(space_id, start_utc, end_utc):
    """Return the list of conflicting reservations (empty list = available)."""
    db = _write_db()
    cursor = db.cursor()
    try:
        return _overlaps(cursor, space_id, start_utc, end_utc)
    finally:
        cursor.close()
        db.rollback()  # end the read snapshot so later checks see fresh data


class ReservationConflict(Exception):
    def __init__(self, conflicts):
        super().__init__('Space is already reserved')
        self.conflicts = conflicts


def create_reservation(user_id, space_id, start_utc, end_utc):
    """Insert a reservation unless it overlaps another one for the same space.

    The Spaces row is locked while checking so two people booking the same
    space at the same moment cannot both succeed.
    """
    db = _write_db()
    db.rollback()
    cursor = db.cursor()
    try:
        cursor.execute('SELECT space_id FROM Spaces WHERE space_id = %s FOR UPDATE', (space_id,))
        if cursor.fetchone() is None:
            raise ValueError('Space not found')
        conflicts = _overlaps(cursor, space_id, start_utc, end_utc)
        if conflicts:
            raise ReservationConflict(conflicts)
        cursor.execute(
            'INSERT INTO Reservations (user_id, space_id, start_time, end_time) '
            'VALUES (%s, %s, %s, %s)', (user_id, space_id, start_utc, end_utc))
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        cursor.close()


def get_member(user_id: int):
    """Return the member with this ID as a dict, or None if there is no such member."""
    db = _write_db()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(
            'SELECT user_id, name, email, membership_end_date, waiver_signed '
            'FROM Users WHERE user_id = %s', (user_id,))
        return cursor.fetchone()
    finally:
        cursor.close()
        db.rollback()


# --------------------------------------------------------------------------
# Add reservation dialog
# --------------------------------------------------------------------------
@st.dialog('Add reservation', width='large')
def add_reservation_dialog(default_day: date):
    try:
        spaces = load_spaces()
    except Exception:
        st.error('Spaces could not be loaded. Check the database connection and try again.')
        return
    if not spaces:
        st.info('There are no spaces to reserve yet.')
        return

    space = st.selectbox('Space', spaces, key='resv_space',
                         format_func=lambda s: f"{s['space_name']}  ({s['space_type']})")

    date_col, start_col, end_col = st.columns(3)
    day = date_col.date_input('Date', value=default_day, key='resv_date')
    start_at = start_col.time_input('Start time', value=time(9, 0), step=900, key='resv_start')
    end_at = end_col.time_input('End time', value=time(10, 0), step=900, key='resv_end')

    # ---- live availability check ----
    available = False
    if not day or start_at is None or end_at is None:
        st.info('Choose a date, start time, and end time.')
    elif end_at <= start_at:
        st.error('End time must be after the start time.')
    else:
        start_utc, end_utc = to_utc(day, start_at), to_utc(day, end_at)
        label = f"{space['space_name']} on {day:%a %b %d, %Y}, {fmt_time(datetime.combine(day, start_at))} - {fmt_time(datetime.combine(day, end_at))}"
        if end_utc <= utc_now():
            st.error('That time frame has already ended. Choose a time that has not passed.')
        else:
            try:
                conflicts = check_availability(space['space_id'], start_utc, end_utc)
            except Exception:
                st.error('Availability could not be checked. Check the database connection and try again.')
            else:
                if conflicts:
                    st.error(f"**{space['space_name']} is not available** for that time frame. It is already reserved:")
                    for _, who, c_start, c_end in conflicts:
                        st.markdown(f'- {fmt_span(to_eastern(c_start), to_eastern(c_end))} &nbsp;by {who}')
                else:
                    available = True
                    st.success(f'**Available:** {label}')

    # ---- member ----
    st.divider()
    member_id = st.number_input('Member ID', min_value=1, step=1, value=None,
                                key='resv_member_id', placeholder='Enter the member ID number')
    member = None
    if member_id is not None:
        try:
            member = get_member(int(member_id))
        except Exception:
            st.error('The member could not be looked up. Check the database connection and try again.')
        else:
            if member is None:
                st.error(f'No member found with ID {int(member_id)}.')
            else:
                st.info(f"Reserving for **{member['name']}** ({member['email']})")
                ends = member['membership_end_date']
                if ends is None or (day and ends < day):
                    st.warning('This member has no active membership for the selected date.')
                if not member['waiver_signed']:
                    st.warning("This member's waiver is not signed.")

    if st.button('Reserve', type='primary', disabled=not (available and member), key='resv_confirm'):
        try:
            create_reservation(member['user_id'], space['space_id'], start_utc, end_utc)
        except ReservationConflict as e:
            st.error('Someone just booked that space for an overlapping time. Adjust the time frame and try again.')
            for _, who, c_start, c_end in e.conflicts:
                st.markdown(f'- {fmt_span(to_eastern(c_start), to_eastern(c_end))} &nbsp;by {who}')
        except Exception:
            st.error('The reservation could not be saved. Check the database connection and try again.')
        else:
            load_day_reservations.clear()
            st.session_state['reservation_flash'] = (
                f"Reserved {space['space_name']} for {member['name']}, {fmt_span(to_eastern(start_utc), to_eastern(end_utc))}.")
            st.session_state['board_date_pending'] = day
            st.rerun()


# --------------------------------------------------------------------------
# Day board
# --------------------------------------------------------------------------
def _shift_day(days: int):
    st.session_state['board_date'] += timedelta(days=days)


def _go_today():
    st.session_state['board_date'] = datetime.now(EASTERN).date()


def _vl_datetime(value: datetime):
    """Vega-Lite needs DateTime objects (not strings) for a temporal axis domain."""
    return alt.DateTime(year=value.year, month=value.month, date=value.day,
                        hours=value.hour, minutes=value.minute)


def _build_board_chart(spaces, bookings, day, window):
    """Timeline board: one row per space, one bar per reservation."""
    first, last = window
    win_start = datetime.combine(day, time.min) + timedelta(hours=first)
    win_end = datetime.combine(day, time.min) + timedelta(hours=last)
    order = [s['space_name'] for s in spaces]
    span = last - first
    scale = alt.Scale(domain=[_vl_datetime(win_start), _vl_datetime(win_end)], nice=False)
    step = 1 if span <= 12 else 2
    ticks = [_vl_datetime(win_start + timedelta(hours=h)) for h in range(0, span + 1, step)]
    axis = alt.Axis(format='%I %p', title=None, grid=True, values=ticks)
    y = alt.Y('Space:N', sort=order, scale=alt.Scale(domain=order), title=None,
              axis=alt.Axis(labelLimit=220))

    lanes = pd.DataFrame({'Space': order, 'Start': win_start, 'End': win_end})
    layers = [alt.Chart(lanes).mark_bar(color='#808080', opacity=0.10, height={'band': 0.85}).encode(
        x=alt.X('Start:T', scale=scale, axis=axis), x2='End:T', y=y)]

    if bookings:
        frame = pd.DataFrame(bookings)
        layers.append(alt.Chart(frame).mark_bar(cornerRadius=3, height={'band': 0.7}).encode(
            x=alt.X('BarStart:T', scale=scale, axis=axis), x2='BarEnd:T', y=y,
            color=alt.Color('Status:N', legend=alt.Legend(title=None, orient='top'),
                            scale=alt.Scale(domain=list(STATUS_COLORS), range=list(STATUS_COLORS.values()))),
            tooltip=['Space:N', 'Member:N', 'When:N', 'Status:N']))

    now = to_eastern(utc_now())
    if win_start <= now <= win_end:
        layers.append(alt.Chart(pd.DataFrame({'Now': [now]})).mark_rule(
            color='#EF4444', strokeDash=[4, 3], strokeWidth=2).encode(x=alt.X('Now:T', scale=scale)))

    height = max(140, 38 * len(order) + 40)
    return alt.layer(*layers).properties(height=height)


def show_reservations_board():
    today = datetime.now(EASTERN).date()
    if 'board_date_pending' in st.session_state:
        st.session_state['board_date'] = st.session_state.pop('board_date_pending')
    st.session_state.setdefault('board_date', today)

    flash = st.session_state.pop('reservation_flash', None)
    if flash:
        st.toast(flash, icon='✅')

    st.caption('Everything booked on a single day. Times are shown in Akron local time (Eastern).')

    prev_col, date_col, next_col, today_col, refresh_col, _, add_col = st.columns(
        [1, 2, 1, 1, 1, 1, 2], vertical_alignment='bottom')
    prev_col.button('◀ Prev', on_click=_shift_day, args=(-1,), width='stretch')
    day = date_col.date_input('Day', key='board_date')
    next_col.button('Next ▶', on_click=_shift_day, args=(1,), width='stretch')
    today_col.button('Today', on_click=_go_today, width='stretch')
    if refresh_col.button('Refresh', width='stretch'):
        load_day_reservations.clear()
        load_spaces.clear()
    if add_col.button('Add reservation', type='primary', width='stretch', key='add_reservation'):
        add_reservation_dialog(day)

    if not day:
        st.info('Choose a day to view.')
        return

    try:
        spaces = load_spaces()
        raw = load_day_reservations(day)
    except Exception:
        st.error('Reservations could not be loaded. Check the database connection and try Refresh.')
        return
    if not spaces:
        st.info('There are no spaces yet.')
        return

    type_col, hours_col = st.columns([1, 2])
    types = sorted({s['space_type'] for s in spaces}, key=str.casefold)
    chosen_type = type_col.selectbox('Sport / space type', ['All'] + types, key='board_type')
    first, last = hours_col.slider('Hours shown', 0, 24, (0, 24), key='board_hours',
                                   format='%d:00', help='Narrow or widen the visible part of the day.')
    shown_spaces = [s for s in spaces if chosen_type in ('All', s['space_type'])]
    by_id = {s['space_id']: s for s in shown_spaces}

    # Build one record per reservation in Eastern wall-clock time.
    day_start = datetime.combine(day, time.min)
    day_end = day_start + timedelta(days=1)
    now = utc_now()
    bookings = []
    for r in raw:
        space = by_id.get(r['space_id'])
        if space is None:
            continue
        start, end = to_eastern(r['start_time']), to_eastern(r['end_time'])
        status = ('Upcoming' if r['start_time'] > now
                  else 'Completed' if r['end_time'] <= now else 'In progress')
        bookings.append({
            'ID': r['reservation_id'], 'UserID': r['user_id'], 'Space': space['space_name'],
            'Member': r['member'], 'Start': start, 'End': end, 'When': fmt_span(start, end),
            'Status': status, 'BarStart': max(start, day_start), 'BarEnd': min(end, day_end)})

    hours_booked = sum((b['BarEnd'] - b['BarStart']).total_seconds() for b in bookings) / 3600
    m1, m2, m3 = st.columns(3)
    m1.metric('Reservations', f'{len(bookings):,}')
    m2.metric('Spaces booked', f"{len({b['Space'] for b in bookings}):,} of {len(shown_spaces):,}")
    m3.metric('Hours booked', f'{hours_booked:,.1f}')

    if not shown_spaces:
        st.info('No spaces match this filter.')
        return
    if first >= last:
        st.info('Choose a wider range of hours.')
        return

    st.altair_chart(_build_board_chart(shown_spaces, bookings, day, (first, last)), width='stretch')
    hidden = [b for b in bookings
              if b['BarEnd'] <= day_start + timedelta(hours=first)
              or b['BarStart'] >= day_start + timedelta(hours=last)]
    if hidden:
        st.caption(f'{len(hidden)} reservation(s) fall outside the hours shown. Widen "Hours shown" to see them.')

    if not bookings:
        st.info(f'Nothing is reserved on {day:%A, %B %d, %Y}.')
        return

    st.subheader(f'Bookings for {day:%A, %B %d}')
    for b in bookings:
        with st.container(border=True):
            when, space, who, status = st.columns([3, 3, 3, 2], vertical_alignment='center')
            when.markdown(f"**{b['When']}**")
            space.write(b['Space'])
            who.page_link('page_members.py', label=b['Member'], query_params={'member_id': str(b['UserID'])})
            status.markdown(f":{STATUS_MARKDOWN[b['Status']]}[●] {b['Status']}")