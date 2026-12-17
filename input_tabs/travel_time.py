import streamlit as st
from pathlib import Path

import streamlit_saves as svs
from column_config import column_config
from help_button import dialog_text_button

def travel_time(inputs:svs.Inputs):
    st.markdown(st.session_state['interface_text']['travel_time'])

    with st.expander('**Inputs**'):
        cols = st.columns(2,gap='large')
        with cols[0]:
            st.markdown('**Value of travel time per hour**')
            inputs.widget(
                st.data_editor,
                'Value of travel time',
                column_config = column_config['money'])
            
        with cols[1]:
                st.markdown('**Proportion of transport purpose trips**')
                inputs.widget(                    
                    st.data_editor,
                    'Transport trip proportion',
                    column_config = column_config['percentage'])
                
        st.markdown('**Average travel speed**')
        inputs.widget(
            st.data_editor,
            'Average travel speed',
            column_config = column_config['Average travel speed'])
        
        dialog_text_button('Travel time')