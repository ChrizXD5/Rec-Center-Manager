import streamlit as st
import runpy
from pathlib import Path
st.set_page_config(page_title='Equipment',layout='wide')
st.title('Equipment')
if st.query_params.get('section') == 'loans':
    st.session_state['view_equipment_section'] = 'Loan History'
    st.query_params.clear()
view=st.segmented_control('View',['Inventory','Loan History','Statistics'],default=None if 'view_equipment_section' in st.session_state else 'Inventory',selection_mode='single',key='view_equipment_section') or 'Inventory'
runpy.run_path(str(Path(__file__).with_name('page_viewRecords.py')),init_globals={
    'EMBEDDED':True,'RECORD_KIND':'Equipment' if view=='Inventory' else 'Equipment loans',
    'STATS_ONLY':view=='Statistics','SHOW_STATS':view=='Statistics'})

if view == 'Statistics':
    from usage_reports import show_rankings
    show_rankings('equipment')
