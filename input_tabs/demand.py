import streamlit as st
from pathlib import Path

import streamlit_saves as svs
from column_config import column_config
from help_button import dialog_text_button

def demand(inputs:svs.Inputs):
    st.markdown(st.session_state['interface_text']['demand'])

    with st.expander('**Inputs: Base case demand**'):
        cols = st.columns(3)
        with cols[0]:
            inputs.widget(
                st.selectbox,
                'Base case demand input method',
                options = ['Simple','By year'])

        if inputs['Base case demand input method'] == 'Simple':
            cols =st.columns(2,gap='large')
            with cols[0]:
                st.markdown('**Opening year demand**')
                inputs.widget(
                    st.data_editor,
                    'Opening year demand',
                    reset_button=False,
                    column_config = column_config['count'])
                
            with cols[1]:
                st.markdown('**Annual growth in demand**')
                inputs.widget(
                    st.data_editor,
                    'Demand growth',
                    reset_button=False,
                    column_config = column_config['percentage'])


        if inputs['Base case demand input method'] == 'By year':
            st.markdown('**Base case demand by year**')
            inputs.widget(
                st.data_editor,
                'Base case demand by year',
                reset_button=False,
                column_config = column_config['mode_count'])

    with st.expander('**Inputs: Project case demand**'):
        cols = st.columns(3)
        with cols[0]:
            inputs.widget(
                st.selectbox,
                'Project case demand input method',
                options = ['Uplift %','Elasticity','By year'], index=0)
        st.divider()

        if inputs['Project case demand input method'] == 'Uplift %':
            cols = st.columns(2,gap='large')
            with cols[0]:
                st.markdown('**Demand increase caused by project**')
                inputs.widget(
                    st.data_editor,
                    'Demand uplift',
                    reset_button=False,
                    column_config = column_config['percentage'])
            
            with cols[1]:
                st.markdown('**Demand ramp-up period**')
                inputs.widget(
                    st.data_editor,
                    'Demand ramp-up period',
                    column_config = column_config['years'])
        
        if inputs['Project case demand input method'] == 'Elasticity':
            cols = st.columns(2,gap='large')
            with cols[0]:
                st.markdown('**Generalised cost elasticity of demand**')
                inputs.widget(
                    st.data_editor,
                    'Generalised cost elasticty of demand')
                
            with cols[1]:
                st.markdown('**Surrounding infrastructure**')
                inputs.widget(
                    st.data_editor,
                    'Surrounding infrastructure',
                    column_config = column_config['proportion'])
                if inputs['Surrounding infrastructure'][' '].sum() != 100:
                    st.error('Surrounding infrastructure must sum to 100%')
                    inputs.invalid_inputs.append('Surrounding infrastructure')

            dialog_text_button('Project case demand elasticity')
            st.divider()

        
        if inputs['Project case demand input method'] == 'By year':
            st.markdown('**Project case demand by year**')
            inputs.widget(
                st.data_editor,
                'Project case demand by year',
                reset_button=False,
                column_config = column_config['mode_count'])
        
        if inputs['Project case demand input method'] == 'Elasticity':
            st.markdown('**Demand ramp-up period**')
            cols = st.columns(3)
            with cols[0]:
                inputs.widget(
                    st.data_editor,
                    'Demand ramp-up period',
                    column_config = column_config['years'])
        
        st.markdown('**Diversion rates for additional project case demand**')
        inputs.widget(
            st.data_editor,
            'Diversion rates',
            column_config = column_config['Diversion rates'])
        if (inputs['Diversion rates'].sum() != 100).any():
            st.error('Diversion rates must sum to 100% for each mode')
            inputs.invalid_inputs.append('Diversion rates')

        if inputs['Project case demand input method'] in ['Elasticity','Uplift %']:
            dialog_text_button('Project case demand')