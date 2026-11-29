import streamlit as st
import runpy
from pathlib import Path
st.set_page_config(page_title='Spaces & Reservations',layout='wide')
st.title('Spaces & Reservations')
view=st.radio('View',['Spaces','Reservations','Statistics'],horizontal=True)
if view == 'Statistics':
    from usage_reports import show_rankings
    show_rankings('spaces')
elif view == 'Reservations':
    from reservations_board import show_reservations_board
    show_reservations_board()
else:
    runpy.run_path(str(Path(__file__).with_name('page_viewRecords.py')),init_globals={'EMBEDDED':True,'RECORD_KIND':view})

