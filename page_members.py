import streamlit as st
import runpy
import pandas as pd
from pathlib import Path
from record_browser import read_connection
st.set_page_config(page_title='Manage Users',layout='wide')
uid=st.query_params.get('member_id')
if not uid:
    runpy.run_path(str(Path(__file__).with_name('page_manageUsers.py')))
else:
    if st.button('Back to member search'):
        st.query_params.clear()
        st.rerun()
    st.page_link('page_equipment.py', label='Back to equipment loans', query_params={'section': 'loans'})
    try:
        uid=int(uid)
        with read_connection() as db:
            c=db.cursor(dictionary=True)
            c.execute('SELECT * FROM Users WHERE user_id=%s',(uid,));member=c.fetchone()
            if not member:
                st.warning('Member not found.');st.stop()
            st.title(member['name'])
            profile,loans,visits,reservations=st.tabs(['Profile','Equipment History','Visit History','Reservations'])
            with profile:
                st.write('User ID:',uid)
                st.write('Email:',member['email'])
                st.write('Membership starts:',member['membership_start_date'])
                st.write('Membership ends:',member['membership_end_date'])
                st.write('Waiver signed:',bool(member['waiver_signed']))
                st.write('Admin notes:',member['admin_notes'] or '')
            for tab,sql in [(loans,"SELECT e.name AS Equipment,l.checkout_time,l.return_time,DATE_ADD(l.checkout_time,INTERVAL e.rentable_length_minutes MINUTE) AS due_time, CASE WHEN l.return_time IS NULL AND DATE_ADD(l.checkout_time,INTERVAL e.rentable_length_minutes MINUTE)<UTC_TIMESTAMP() THEN 'Overdue' WHEN l.return_time IS NULL THEN 'Loaned' WHEN l.return_time>DATE_ADD(l.checkout_time,INTERVAL e.rentable_length_minutes MINUTE) THEN 'Returned late' ELSE 'Returned' END AS Status FROM EquipmentCheckout l JOIN Equipment e USING(equipment_id) WHERE l.user_id=%s ORDER BY l.checkout_time DESC"),(visits,'SELECT checkin_time,checkout_time FROM CheckInLog WHERE user_id=%s ORDER BY checkin_time DESC'),(reservations,'SELECT s.space_name,r.start_time,r.end_time FROM Reservations r JOIN Spaces s USING(space_id) WHERE r.user_id=%s ORDER BY r.start_time DESC')]:
                c.execute(sql,(uid,));rows=c.fetchall()
                with tab:
                    st.caption('Times shown in Eastern time.')
                    if rows:
                        frame=pd.DataFrame(rows)
                        for col in frame:
                            if col.endswith('_time'):
                                frame[col]=pd.to_datetime(frame[col],utc=True).dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d %H:%M:%S %Z').fillna('Open')
                        st.dataframe(frame,hide_index=True,width='stretch')
                    else:st.info('No records.')
            c.close()
    except (ValueError,TypeError):st.error('Invalid member ID.')
