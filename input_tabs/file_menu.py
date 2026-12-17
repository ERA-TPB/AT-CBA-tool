import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime

import read_defaults
import streamlit_saves as svs
from help_button import dialog_text_button


def reset_app(new_state):
    st.warning('Any unsaved changes will be lost')
    if st.button('Confirm'):
        st.session_state.clear()
        st.session_state['app_state'] = 'entry'
        st.session_state['file_state'] = new_state
        st.rerun()

def new():
    index_date_path = Path(__file__).resolve().parent.parent / 'index' / 'latest_index_date.txt'
    with open(index_date_path, encoding='utf-8') as file:
        last_date = file.read()
        last_date = datetime.fromisoformat(last_date)
    with st.form('new_form'):
        project_name = st.text_input('Project name','Example Park Veloway')
        base_year = st.number_input('Year construction commences',value=2025,min_value=2012)
        construction_period = st.number_input('Construction period (years)',value=1,min_value=1)
        prices_date = st.date_input(
            'Base date for prices ',
            value = datetime(2022,12,1),#ATAP default
            min_value = datetime(2012,5,15),
            max_value=last_date)
        assessment_period = st.number_input('Assessment period (years after opening)',value=30,min_value=1)
        submitted = st.form_submit_button('Start new project')
        if submitted:
            filename_error = svs.validate_windows_filename(project_name)
            if filename_error:
                st.error(filename_error)
                st.stop()

            project_name = project_name.strip()

            with st.spinner('Indexing inputs'):
                defaults = read_defaults.read_defaults(prices_date)
                del(st.session_state['file_state'])

                defaults['Project name'] = project_name
                defaults['Base prices date'] = prices_date
                defaults['Base year'] = base_year
                defaults['Construction period'] = construction_period
                opening_year = base_year+construction_period
                defaults['Opening year'] = opening_year
                last_year = base_year+construction_period+assessment_period
                defaults['Assessment years'] = list(range(base_year,last_year))
                defaults['Operating years'] = list(range(opening_year,last_year))
                defaults['Costs by year'] = pd.DataFrame(
                    data = 0.0,
                    index = defaults['Assessment years'],
                    columns = ['Capital cost','Operating cost']
                )
                defaults['Base case demand by year'] = pd.DataFrame(
                    data = 0.0,
                    index = defaults['Operating years'],
                    columns = list(defaults['Average travel speed'].index)
                )

                defaults['Project case demand by year'] = pd.DataFrame(
                    data = 0.0,
                    index = defaults['Operating years'],
                    columns = list(defaults['Average travel speed'].index)
                )
                
                inputs = svs.Inputs(defaults=defaults)
                st.session_state['app_state'] = 'main'
            st.rerun()
    dialog_text_button('Starting a new project')
    

def load():
    uploaded = st.file_uploader('Upload saved project')
    if uploaded is not None:
        inputs = svs.load_save(uploaded)
        if inputs is None:
            return

        del(st.session_state['file_state'])
        st.session_state['app_state'] = 'main'
        st.rerun()

def save_helper(save_container,inputs:svs.Inputs,filename:str='Project.json'):
    '''
    Must be called after all input widgets. Allows placing save button
    in st.container in any part of the streamlit interface.
    '''
    if 'file_state' in st.session_state and st.session_state['file_state'] == 'save':
        with save_container:
            inputs.download_button('Download',filename)

def file_menu():
    if st.session_state['app_state'] == 'main':
        st.markdown(st.session_state['interface_text']['file'])
    
    cols = st.columns(3) 
    with cols[0]:
        if st.button('New project'):
            st.session_state['file_state'] = 'new'
    with cols[1]:
        if st.button('Load project'):
            st.session_state['file_state'] = 'load'
    
    if 'file_state' in st.session_state:
        
        if st.session_state['app_state'] == 'main':
            if st.session_state['file_state'] == 'new': reset_app('new')
            if st.session_state['file_state'] == 'load': reset_app('load')

        if st.session_state['app_state'] == 'entry':
            if st.session_state['file_state'] == 'new': new()
            if st.session_state['file_state'] == 'load': load()

    if st.session_state['app_state'] == 'main':
        with cols[2]:
            if st.button('Save project'):
                st.session_state['file_state'] = 'save'

        save_container = st.container()
        return save_container
