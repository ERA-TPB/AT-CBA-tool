import streamlit as st
from pathlib import Path

import streamlit_saves as svs
from column_config import column_config
from help_button import dialog_text_button

def project_details(inputs):
    st.markdown(st.session_state['interface_text']['project_details'])
    
    with st.expander('**Inputs: Infrastructure**'):
        cols = st.columns(2,gap='large')
        with cols[0]:
            st.markdown('**Base case infrastructure**')
            inputs.widget(
                st.data_editor,
                'Base case infrastructure',
                reset_button=False,
                column_config=column_config['distance']
            )

        with cols[1]:
            st.markdown('**Project case infrastructure**')
            inputs.widget(
                st.data_editor,
                'Project case infrastructure',
                reset_button=False,
                column_config=column_config['distance']
            )
        
        dialog_text_button('Infrastructure')

    with st.expander('**Inputs: Costs**'):
        cols = st.columns(3)
        with cols[0]:
            inputs.widget(
                st.selectbox,
                'Cost input method',
                options = ['Simple','By year']
            )
        if inputs['Cost input method'] == 'Simple':
            cols = st.columns(2)
            with cols[0]:
                inputs.widget(
                    st.data_editor,
                    'Project costs',
                    reset_button=False,
                    column_config = column_config['money']
                    )
                
            with cols[1]:
                inputs.widget(
                    st.data_editor,
                    'Annual operating cost increase',
                    reset_button=False,
                    column_config = column_config['percentage']
                    )
                
        elif inputs['Cost input method'] == 'By year':
            inputs.widget(
                st.data_editor,
                'Costs by year',
                column_config = column_config['Costs by year']
                    )