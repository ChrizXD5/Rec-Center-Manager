import streamlit as st
import runpy
from pathlib import Path
st.set_page_config(page_title='Spaces & Reservations',layout='wide')
st.title('Spaces & Reservations')
view=st.radio('View',['Spaces','Reservations'],horizontal=True)
runpy.run_path(str(Path(__file__).with_name('page_viewRecords.py')),init_globals={'EMBEDDED':True,'RECORD_KIND':view})
