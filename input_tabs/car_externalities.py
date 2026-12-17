import streamlit as st
from pathlib import Path

import streamlit_saves as svs
from column_config import column_config
from help_button import dialog_text_button

def car_externalities(inputs:svs.Inputs):

    st.markdown(st.session_state['interface_text']['car_externalities'])

    with st.expander('**Inputs**'):
        cols = st.columns(2,gap='medium')
        with cols[0]:
            st.markdown('**Decongestion benefits per km**')
            inputs.widget(
                st.data_editor,
                'Decongestion benefits',
                column_config = column_config['money'])
        with cols[1]:
            st.markdown('**Environmental benefits per km**')
            inputs.widget(
                st.data_editor,
                'Environmental benefits',
                column_config = column_config['money'])

        # dialog_text_button('Car externalities')    