import streamlit as st
import pandas as pd

from pathlib import Path

import streamlit_saves as svs
from input_tabs.file_menu import file_menu, save_helper

from input_tabs.project_details import project_details
from input_tabs.demand import demand
from input_tabs.travel_time import travel_time
from input_tabs.safety import safety
from input_tabs.health import health
from input_tabs.car_externalities import car_externalities
from input_tabs.discount_rate import discount_rate
from input_tabs.sensitivity_tests import sensitivity_tests

from help_button import dialog_text_button
from results import do_cba


st.html("""
    <style>
        .stMainBlockContainer {
            max-width:60rem;
        }
    </style>
    """
)

disable_interface_text = True

if 'app_state' not in st.session_state:
    st.session_state['app_state'] = 'entry'


if 'interface_text' not in st.session_state:
    text_path = Path('text')
    st.session_state['interface_text'] = {
        file.stem: file.read_text(encoding="utf-8")
        for file in text_path.glob("*.txt")
    }
    if disable_interface_text:
        for title in st.session_state['interface_text']:
            if title in ['file','subtitle']:
                continue
            st.session_state['interface_text'][title] = ''


interface_text = st.session_state['interface_text']

if st.session_state['app_state'] == 'entry':
    title_help = None
else:
    title_help = interface_text['subtitle']

st.title(
    'Active Travel Economic Appraisal',
    text_alignment='center',
    help=title_help)

results_containers = {}

if st.session_state['app_state'] == 'entry':
    st.markdown(interface_text['subtitle'])

    save_container = file_menu()

if st.session_state['app_state'] == 'main':

    tab_names = [
        'File',
        'Project details',
        'Demand',
        'Travel time',
        'Safety',
        'Health',
        'Car externalities',
        'Results',
        'Sensitivity tests'
        ]
    tabs = dict(zip(tab_names,st.tabs(tab_names,default='Project details')))
    
    with tabs['File']:
        save_container = file_menu()
    
    inputs = svs.Inputs()
    for var in [
        'Project name',
        'Assessment years',
        'Operating years',
        'Base year',
        'Opening year',
        'Construction period',
        'Base prices date'
        ]:
        inputs.set_from_saved(var)

    with tabs['Project details']:
        project_details(inputs)
    
    with tabs['Demand']:
        demand(inputs)
        with st.expander('**Outputs: Demand explorer**'):
            results_containers['Demand'] = st.container()
    
    with tabs['Travel time']:
        travel_time(inputs)
        with st.expander('**Outputs: Travel time benefits**'):
            results_containers['Travel time benefits'] = st.container()
    
    with tabs['Safety']:
        safety(inputs)
        with st.expander('**Outputs: Safety benefits**'):
            results_containers['Safety benefits'] = st.container()
    
    with tabs['Health']:
        health(inputs)
        with st.expander('**Outputs: Health benefits**'):
            results_containers['Health benefits'] = st.container()
    
    with tabs['Car externalities']:
        car_externalities(inputs)
        with st.expander('**Outputs: Benefits from reduced vehicle travel**'):
            results_containers['Car externalities'] = st.container()

    with tabs['Results']:
        text_path = Path('text')
        st.markdown(interface_text['results'])
        
        with st.expander('**Inputs**'):
            discount_rate(inputs)
            dialog_text_button('Discount rate') 

        with st.expander('**Outputs: Results**'):
            results_containers['Headline results'] = st.container()
        with st.expander('**Outputs: Detailed results**'):
            results_containers['Detailed results'] = st.container()
    
    cba_output = do_cba(inputs, results_containers, input_warnings=True, return_flows=True, return_results=True)

    with tabs['Sensitivity tests']:
        st.markdown(interface_text['sensitivity_tests'])

        sensitivity_results = sensitivity_tests(inputs)

    with tabs['Results']:
        if st.button('Generate report'):
            from pdf_generator import generate_pdf

            pdf_filename = inputs['Project name'] + '.pdf'
            filename_error = svs.validate_windows_filename(pdf_filename)
            if filename_error:
                st.error(f'Cannot generate report: {filename_error}')
                st.stop()

            buffer = generate_pdf(
                inputs = inputs,
                cba_output = cba_output,
                sensitivity_results=sensitivity_results)

            st.download_button(
                label="Download PDF",
                data=buffer.getvalue(),
                file_name=inputs['Project name']+'.pdf',
                mime="application/pdf"
            )

    save_helper(
        save_container,
        inputs,
        filename=inputs['Project name']+'.json')