"""Read-only equipment summaries and usage rankings using the existing schema."""
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import pandas as pd
import altair as alt
import streamlit as st
from record_browser import read_connection,local_date_bounds

def query(sql,params=()):
    with read_connection() as db:
        c=db.cursor(dictionary=True)
        try:
            c.execute(sql,tuple(params));return c.fetchall()
        finally:c.close()

def inventory_summary(search=''):
    term='%'+search.strip().replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%'
    rows=query("""SELECT CASE WHEN e.service_status='maintenance' THEN 'Maintenance'
        WHEN e.service_status='retired' THEN 'Retired'
        WHEN EXISTS(SELECT 1 FROM EquipmentCheckout l WHERE l.equipment_id=e.equipment_id AND l.return_time IS NULL)
        THEN 'Checked out' ELSE 'Available' END AS Status,COUNT(*) AS Items
        FROM Equipment e WHERE e.name LIKE %s OR e.equipment_type LIKE %s GROUP BY Status""",(term,term))
    counts={s:0 for s in ['Checked out','Available','Maintenance','Retired']}
    counts.update({r['Status']:r['Items'] for r in rows})
    return counts

def set_inventory_status(status):st.session_state['view_status_Equipment']=status

def show_inventory_summary(search):
    counts=inventory_summary(search)
    st.subheader('Equipment counts')
    cols=st.columns(5)
    for col,(label,n) in zip(cols,[('Total',sum(counts.values())),*counts.items()]):
        col.button(f'{label}: {n}',key='inventory_count_'+label,
            on_click=set_inventory_status,args=('All' if label=='Total' else label,),width='stretch')
    chart=alt.Chart(pd.DataFrame([{'Status':k,'Items':v} for k,v in counts.items()])).mark_bar().encode(
        x=alt.X('Status:N',sort=list(counts)),y=alt.Y('Items:Q',axis=alt.Axis(tickMinStep=1)),
        color=alt.Color('Status:N',scale=alt.Scale(domain=list(counts),range=['#EF4444','#22C55E','#EAA400','#808080']),legend=None),tooltip=['Status','Items'])
    with st.expander('Equipment distribution'):
        st.altair_chart(chart,width='stretch')

def period_dates(period,anchor):
    if period=='Day':return anchor,anchor
    if period=='Week':
        start=anchor-timedelta(days=anchor.weekday());return start,start+timedelta(days=6)
    if period=='Month':
        start=anchor.replace(day=1);end=(start.replace(day=28)+timedelta(days=4)).replace(day=1)-timedelta(days=1)
        return start,end
    return anchor.replace(month=1,day=1),anchor.replace(month=12,day=31)

def rankings(kind,group,dates,metric='Bookings'):
    start,end=local_date_bounds(*dates)
    if kind=='equipment':
        group_sql='e.equipment_type' if group=='Equipment type' else 'e.equipment_id,e.name'
        label='e.equipment_type' if group=='Equipment type' else "CONCAT(e.name,' (#',e.equipment_id,')')"
        return query(f'''SELECT {label} AS Name,COUNT(*) AS Checkouts FROM EquipmentCheckout l
            JOIN Equipment e ON e.equipment_id=l.equipment_id WHERE l.checkout_time>=%s AND l.checkout_time<%s
            GROUP BY {group_sql} ORDER BY Checkouts DESC,Name''',(start,end))
    group_sql='s.space_type' if group=='Sport' else 's.space_id,s.space_name'
    label='s.space_type' if group=='Sport' else 's.space_name'
    order='Bookings' if metric=='Bookings' else 'Hours'
    return query(f'''SELECT {label} AS Name,COUNT(*) AS Bookings,
        ROUND(SUM(TIMESTAMPDIFF(SECOND,r.start_time,r.end_time))/3600,2) AS Hours
        FROM Reservations r JOIN Spaces s ON s.space_id=r.space_id
        WHERE r.start_time>=%s AND r.start_time<%s GROUP BY {group_sql} ORDER BY {order} DESC,Name''',(start,end))

def show_rankings(kind):
    st.subheader('Borrowing popularity' if kind=='equipment' else 'Space and sport popularity')
    prefix='ranking_'+kind
    period=st.selectbox('Period',['Day','Week','Month','Year','Custom'],index=3,key=prefix+'_period')
    today=datetime.now(ZoneInfo('America/New_York')).date()
    if period=='Custom':
        dates=st.date_input('Date range',value=(today-timedelta(days=30),today),key=prefix+'_dates')
        if len(dates)!=2:st.info('Choose both dates.');return
    else:
        anchor=st.date_input('Date in period',value=today,key=prefix+'_anchor')
        dates=period_dates(period,anchor)
    group=st.radio('Group by',['Equipment type','Individual item'] if kind=='equipment' else ['Space','Sport'],horizontal=True,key=prefix+'_group')
    metric='Checkouts' if kind=='equipment' else st.radio('Rank by',['Bookings','Hours'],horizontal=True,key=prefix+'_metric')
    st.caption(f'{dates[0]} through {dates[1]} (Eastern). Counts use the checkout or reservation start date.'
               +('' if kind=='equipment' else ' Sport popularity measures reservations, not attendance.'))
    try:rows=rankings(kind,group,dates,metric)
    except Exception:st.error('The report could not be loaded. Please try again.');return
    if not rows:st.info('No activity in this period. Choose another date or a wider period.');return
    frame=pd.DataFrame(rows)
    if 'Hours' in frame:frame['Hours']=frame['Hours'].astype(float)
    st.dataframe(frame,hide_index=True,width='stretch')
    chart=alt.Chart(frame.head(15)).mark_bar().encode(
        x=alt.X(metric+':Q',title=metric),y=alt.Y('Name:N',sort='-x',title=None),tooltip=list(frame.columns))
    st.altair_chart(chart,width='stretch')
