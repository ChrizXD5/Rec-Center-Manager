"""Browse project records without changing database data."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import streamlit as st
import pandas as pd
import altair as alt
from connections import getConnection
from loan_statistics import fetch_loan_statistics
from record_browser import RECORDS, fetch_records, fetch_search_options, local_date_bounds

EASTERN = ZoneInfo('America/New_York')


def clear_filters():
    for key in list(st.session_state):
        if key.startswith('view_') and key != 'view_kind':
            del st.session_state[key]


def change_page(key, value):
    st.session_state[key] = value


def show_overdue():
    st.session_state['view_status_Equipment loans'] = 'Overdue'
    st.session_state['view_equipment_section'] = 'Loan History'


def status_style(value):
    colors = {
        'Overdue': ('#FDE8E8', '#9B1C1C'),
        'Returned': ('#DEF7EC', '#03543F'),
        'Available': ('#DEF7EC', '#03543F'),
        'Completed': ('#DEF7EC', '#03543F'),
        'Still inside': ('#DEF7EC', '#03543F'),
        'Checked out': ('#FDE8E8', '#9B1C1C'),
        'Loaned': ('#FEF3C7', '#92400E'),
        'Maintenance': ('#FEF3C7', '#92400E'),
        'Retired': ('#E5E7EB', '#374151'),
    }
    if value not in colors:
        return ''
    _, text = colors[value]
    text = {'#9B1C1C': '#EF4444', '#03543F': '#22C55E', '#92400E': '#EAA400', '#374151': '#808080'}.get(text, text)
    return f'color: {text}; font-weight: bold'


def checkout_equipment(equipmentID: int, userID: int):
    db = getConnection()
    cursor = db.cursor()
    
    # check if item is already checked out
    query = f"""
    SELECT user_id
    FROM EquipmentCheckout
    WHERE return_time IS NULL AND equipment_id = {equipmentID};
    """
    cursor.execute(query)
    result = cursor.fetchone()
    db.rollback()
    if  result is not None:
        raise Exception("Equipment is already checked out")
    
    # create checkout
    query = f"""
    INSERT INTO EquipmentCheckout (user_id, equipment_id, checkout_time)
    VALUES ({userID}, {equipmentID}, NOW());
    """
    cursor.execute(query)
    db.commit()

def checkin_equipment(equipmentID: int):
    db = getConnection()
    cursor = db.cursor()

    query = f"""
    SELECT checkout_id
    FROM EquipmentCheckout
    WHERE return_time IS NULL AND equipment_id = {equipmentID};
    """
    cursor.execute(query)
    result = cursor.fetchone()
    db.rollback()
    if  result is None:
        raise Exception("This equipment is not checked out")

    query = f"""
    UPDATE EquipmentCheckout
    SET return_time = NOW()
    WHERE return_time IS NULL AND equipment_id = {equipmentID};
    """
    cursor.execute(query)
    db.commit()

@st.dialog('Check out equipment')
def checkout_dialog():
    equipment_id = st.number_input('Equipment ID', min_value=1, step=1, value=None)
    user_id = st.number_input('Member ID', min_value=1, step=1, value=None)
    if st.button('Confirm check out', type='primary'):
        if equipment_id is None or user_id is None:
            st.error('Enter both an equipment ID and a member ID.')
            return
        try:
            checkout_equipment(int(equipment_id), int(user_id))
        except Exception as e:
            st.error(f'Could not check out: {e}')
        else:
            st.session_state['equipment_flash'] = (
                f'Equipment {int(equipment_id)} checked out to member {int(user_id)}.')
            st.rerun()


@st.dialog('Check in equipment')
def checkin_dialog():
    equipment_id = st.number_input('Equipment ID', min_value=1, step=1, value=None)
    if st.button('Confirm check in', type='primary'):
        if equipment_id is None:
            st.error('Enter an equipment ID.')
            return
        try:
            checkin_equipment(int(equipment_id))
        except Exception as e:
            st.error(f'Could not check in: {e}')
        else:
            st.session_state['equipment_flash'] = f'Equipment {int(equipment_id)} checked in.'
            st.rerun()

if not globals().get('EMBEDDED'): st.set_page_config(page_title='View Records', layout='wide')
if not globals().get('EMBEDDED'): st.title('View Records')
st.caption('Browse spaces, equipment, visits, loans, and reservations. Times are shown in Akron local time (Eastern).')
kind = globals().get('RECORD_KIND') or st.selectbox('Records', list(RECORDS), key='view_kind')
left, middle, right = st.columns([3, 2, 1])
if kind in ('Spaces', 'Equipment', 'Equipment loans', 'Reservations'):
    try:
        suggestions = fetch_search_options(kind)
    except Exception:
        suggestions = []
        st.warning('Search suggestions are unavailable. You can still enter a search.')
    search = left.selectbox('Search', suggestions, index=None, accept_new_options=True,
        placeholder='Choose or type to search...', key=f'view_search_{kind}',
        help='Choose a category or name, or type your own search and press Enter.') or ''
else:
    search = left.text_input('Search', placeholder='Search by member name...', key=f'view_search_{kind}')
options = ['All']
if kind == 'Equipment': options += ['Available', 'Checked out', 'Maintenance', 'Retired']
if kind == 'Check-ins': options += ['Open', 'Closed']
if kind == 'Equipment loans': options += ['Loaned', 'Overdue', 'Returned']
status = middle.selectbox('Status', options, disabled=len(options) == 1, key=f'view_status_{kind}')
if kind == 'Equipment':
    from usage_reports import show_inventory_summary
    show_inventory_summary(search)
page_size = right.selectbox('Rows', [25, 50, 100], index=1, key='view_size')

date_bounds = None
if kind in ('Check-ins', 'Equipment loans', 'Reservations'):
    if st.toggle('Filter by start date', key=f'view_date_enabled_{kind}'):
        today = datetime.now(EASTERN).date()
        date_range = st.date_input('Start date range',
            value=(today - timedelta(days=30), today),
            key=f'view_dates_{kind}',
            help='Includes records that started on these dates in Eastern time.')
        if len(date_range) != 2:
            st.info('Choose both dates to show results.')
            st.stop()
        date_bounds = local_date_bounds(*date_range)

refresh, clear, _ = st.columns([2, 2, 3])
refresh.button('Refresh records')
clear.button('Clear filters', on_click=clear_filters)

if not globals().get('STATS_ONLY'):
    flash = st.session_state.pop('equipment_flash', None)
    if flash:
        st.toast(flash, icon='✅')
    page_key = f'view_page_{kind}_{search}_{status}_{page_size}_{date_bounds}'
    page = st.session_state.get(page_key, 1)
    try:
        totals, count, current_page, pages, rows = fetch_records(
            kind, search, status, page, page_size, date_bounds=date_bounds)
    except Exception:
        st.error('Records could not be loaded. Check the database connection and try Refresh records.')
        st.stop()
    st.session_state[page_key] = current_page
    
    for column, (label, total) in zip(st.columns(len(totals)), totals.items()):
        column.metric('Loans' if label == 'Equipment loans' else label, f'{total:,}')
    st.subheader(kind)
    if count == 0:
        st.info('No records match these filters.')
    else:
        first = (current_page - 1) * page_size + 1
        st.caption(f'{count:,} matching records | Showing {first:,}-{first + len(rows) - 1:,}')
        frame = pd.DataFrame(rows)
        for field in ['Check-in', 'Check-out', 'Checked out', 'Due', 'Returned', 'Starts', 'Ends']:
            if field in frame:
                frame[field] = frame[field].map(
                    lambda v: v.replace(tzinfo=timezone.utc).astimezone(EASTERN).strftime('%Y-%m-%d %H:%M:%S %Z')
                    if pd.notna(v) else 'Still inside' if field == 'Check-out'
                    else 'Not returned' if field == 'Returned' else 'Not recorded')
        display = frame.style.map(status_style, subset=['Status']) if 'Status' in frame else frame
        if 'User ID' in frame:
            st.caption('Select a member or borrower row to open their details in this tab.')
            selection_key = f"member_rows_{kind}_{search}_{status}_{current_page}_{st.session_state.get('member_navigation_count',0)}"
            event = st.dataframe(display, hide_index=True, width='stretch',
                key=selection_key, on_select='rerun', selection_mode='single-row')
            if event.selection.rows:
                selected = frame.iloc[event.selection.rows[0]]['User ID']
                if pd.notna(selected):
                    st.session_state['member_navigation_count'] = st.session_state.get('member_navigation_count',0)+1
                    st.switch_page('page_members.py', query_params={'member_id': str(int(selected))})
                else:
                    st.info('This item has no current borrower.')
        else:
            st.dataframe(display, hide_index=True, width='stretch')
    
    if kind == 'Equipment':
        check_out, check_in, _ = st.columns([2, 2, 3])
        if check_out.button('Check Out', key='equipment_check_out', width='stretch'):
            checkout_dialog()
        if check_in.button('Check In', key='equipment_check_in', width='stretch'):
            checkin_dialog()
    previous, label, following = st.columns([2, 3, 2], vertical_alignment='center')
    previous.button('Previous', disabled=current_page <= 1,
        on_click=change_page, args=(page_key, current_page - 1), width='stretch')
    label.markdown(f'Page **{current_page:,}** of **{pages:,}**')
    following.button('Next', disabled=current_page >= pages,
        on_click=change_page, args=(page_key, current_page + 1), width='stretch')


if kind == 'Equipment loans' and globals().get('SHOW_STATS', True):
    with st.expander('Statistics', expanded=bool(globals().get('STATS_ONLY'))):
        st.caption('Based on all loans matching your search and start dates, across every status and page.')
        try:
            stats = fetch_loan_statistics(search, date_bounds)
        except Exception:
            st.warning('Statistics could not be loaded. Try Refresh records.')
        else:
            st.caption('As of ' + stats['as_of'].replace(tzinfo=timezone.utc).astimezone(EASTERN).strftime('%Y-%m-%d %H:%M:%S %Z'))
            first, second, third = st.columns(3)
            first.metric('Loaned (not overdue)', f"{stats['not_due']:,}")
            second.metric('Overdue loans', f"{stats['overdue']:,}")
            third.metric('Returned loans', f"{stats['returned']:,}")
            if stats['outstanding']:
                st.button(f"Show overdue loans ({stats['overdue_percent']:.1f}% of outstanding)",
                    disabled=stats['overdue']==0, on_click=show_overdue, type='primary')
                st.caption(f"{stats['overdue']:,} of {stats['outstanding']:,} outstanding loans are overdue.")
            else:
                st.info('There are no outstanding loans for this search.')
            duration, longest = st.columns(2)
            duration.metric('Total overdue hours', f"{stats['overdue_hours']:,.1f}")
            longest.metric('Longest overdue loan (hours)', f"{stats['longest_hours']:,.1f}")

            st.subheader('Loan statuses now')
            if stats['total']:
                distribution = pd.DataFrame([
                    {'Status':'Overdue','Loans':stats['overdue']},
                    {'Status':'Loaned','Loans':stats['not_due']},
                    {'Status':'Returned','Loans':stats['returned']},
                ])
                distribution = distribution[distribution.Loans>0]
                pie = alt.Chart(distribution).mark_arc(innerRadius=65).encode(
                    theta=alt.Theta('Loans:Q'),
                    color=alt.Color('Status:N', scale=alt.Scale(
                        domain=['Loaned','Overdue','Returned'],range=['#EAA400','#EF4444','#22C55E'])),
                    tooltip=['Status:N','Loans:Q'],
                ).properties(height=260)
                st.altair_chart(pie, width='stretch')

            st.subheader('Overdue trend')
            measure = st.radio('Measure', ['Overdue loans', 'Total overdue hours'],
                horizontal=True, key='view_loan_trend_measure')
            trend = alt.Chart(pd.DataFrame(stats['trend'])).mark_line(
                color='#EF4444', point=True).encode(
                    x=alt.X('Date:O',title='Date (Eastern)',axis=alt.Axis(labelAngle=-45,labelOverlap=True)),
                    y=alt.Y(measure+':Q',title=measure,scale=alt.Scale(zero=True)),
                    tooltip=['Date:N','Overdue loans:Q','Total overdue hours:Q'],
                ).properties(height=260)
            st.altair_chart(trend, width='stretch')
            st.caption('Past 30 days: outstanding overdue loans at the end of each day. Today shows the current balance. Hours accumulate only while a loan is overdue and unreturned.')
