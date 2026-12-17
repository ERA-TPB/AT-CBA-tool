import streamlit as st
from pathlib import Path

import streamlit_saves as svs
from column_config import column_config
from help_button import dialog_text_button

def safety(inputs:svs.Inputs):
    st.markdown(st.session_state['interface_text']['safety'])

    with st.expander('**Inputs**'):
        cols = st.columns([2,5],gap='large')
        with cols[0]:
            st.markdown('**Base crash cost per km**')
            inputs.widget(
                st.data_editor,
                'Base crash costs',
                column_config = column_config['money']
            )
        with cols[1]:
            st.markdown('**Relative risk**')
            inputs.widget(
                st.data_editor,
                'Relative risk',
                column_config = column_config['Relative risk'])
        
        dialog_text_button('Safety')