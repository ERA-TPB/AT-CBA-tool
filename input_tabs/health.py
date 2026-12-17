import streamlit as st
from pathlib import Path

import streamlit_saves as svs
from column_config import column_config
from help_button import dialog_text_button

def health(inputs:svs.Inputs):
    st.markdown(st.session_state['interface_text']['health'])

    with st.expander('**Inputs**'):
        cols = st.columns(2,gap='xlarge')
        with cols[0]:
            st.markdown('**Average trip length**')
            inputs.widget(
                st.data_editor,
                'Average trip length',
                column_config = column_config['distance'])
        
        with cols[1]:
            st.markdown('**Private health benefit treatment**')
            inputs.widget(                
                st.selectbox,
                'Treat morbidity and mortality costs as',
                options = ['Perceived','Unperceived'])
            
        
        
        cols = st.columns(2,gap='medium')
        with cols[0]:
            st.markdown('**Health system costs avoided per km**')
            inputs.widget(
                st.data_editor,
                'Health system costs',
                column_config = column_config['money'])
        
        with cols[1]:
            st.markdown('**Morbidity and mortality costs avoided per km**')
            inputs.widget(
                st.data_editor,
                'Morbidity and mortality costs',
                column_config = column_config['money'])
            
        dialog_text_button('Health')

        