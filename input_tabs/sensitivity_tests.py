import streamlit as st
import pandas as pd

import streamlit_saves as svs
from column_config import column_config
from help_button import dialog_text_button
from results import do_cba
import calculations as calcs
import flat_pandas as fpd

def simple_sensitivity_test(
        input_name:str,
        input_value,
        inputs:svs.Inputs):
    '''
    Adjust a single number input and re-calculate CBA results
    '''
    new_inputs = inputs.copy()
    new_inputs[input_name].loc[input_name,' '] = input_value

    results = do_cba(new_inputs,return_results=True)
    return results

def df_sensitivity_test(
        input_name:str,
        percentage_change:float|int,
        inputs:svs.Inputs,
        column_name=None):
    '''
    Increase all values in an input dataframe by a percentage change and
    re-calculate CBA results. Specifying a column name restricts the change
    to that column in the dataframe.
    '''
    new_inputs = inputs.copy()
    if column_name is None:
        new_inputs[input_name] = new_inputs[input_name]*(1+percentage_change/100)
    else:
        new_inputs[input_name][column_name] = (
            new_inputs[input_name][column_name]*(1+percentage_change/100))

    results = do_cba(new_inputs,return_results=True)
    return results

def do_sensitivity_tests(inputs:svs.Inputs):
    '''
    Implements each of the sensitivity tests from the Sensitivity test
    tab.
    '''
    results = {}
    test_inputs = inputs['Sensitivity tests']
    for variable in test_inputs.index:
        for test in test_inputs.columns:
            test_name = test + ' ' + variable
            test_input = test_inputs.loc[variable,test]

            if variable == 'Discount rate':
                result = simple_sensitivity_test(
                    'Discount rate',
                    test_input,
                    inputs)
            
            elif variable in ['Capital cost','Operating cost']:
                if inputs['Cost input method'] == 'Simple':
                    
                    if variable == 'Capital cost': row = 'Total capital cost'
                    elif variable == 'Operating cost': row = 'Annual operating cost'

                    new_inputs = inputs.copy()
                    multiplier = 1+test_input/100
                    project_costs = new_inputs['Project costs']
                    if ' ' in project_costs.columns:
                        value_column = ' '
                    elif 'Value' in project_costs.columns:
                        value_column = 'Value'
                    elif len(project_costs.columns) == 1:
                        value_column = project_costs.columns[0]
                    else:
                        raise KeyError('Project costs value column')
                    project_costs.loc[row, value_column] = (
                        project_costs.loc[row, value_column]*multiplier)
                    
                    result = do_cba(new_inputs,return_results=True)
                
                elif inputs['Cost input method'] == 'By year':
                    result = df_sensitivity_test(
                        'Costs by year',
                        test_input,
                        inputs,
                        variable
                    )
            
            elif variable == 'Base demand':
                if inputs['Base case demand input method'] == 'Simple':
                    result = df_sensitivity_test(
                        'Opening year demand',
                        test_input,
                        inputs
                    )
                elif inputs['Base case demand input method'] == 'By year':
                    result = df_sensitivity_test(
                        'Base case demand by year',
                        test_input,
                        inputs
                    )
            
            elif variable == 'Trip distance':
                result = df_sensitivity_test(
                    'Average trip length',
                    test_input,
                    inputs
                )

            elif variable == 'Induced demand':
                if inputs['Project case demand input method'] == 'Uplift %':
                    result = df_sensitivity_test(
                        'Demand uplift',
                        test_input,
                        inputs
                    )
                
                elif inputs['Project case demand input method'] == 'Elasticity':
                    result = df_sensitivity_test(
                        'Generalised cost elasticty of demand',
                        test_input,
                        inputs
                    )
                
                elif inputs['Project case demand input method'] == 'By year':
                    #Because induced demand isn't an input, where the user has input
                    #project case demand manually, induced demand has to be calculated
                    #to work out what an x% change in induced demand amounts to
                    flat_inputs = calcs.flatten_inputs(inputs)
                    base_case_demand = calcs.calculate_base_case_demand(flat_inputs)
                    project_case_demand = calcs.calculate_project_case_demand(flat_inputs,base_case_demand,None)
                    project_case_demand = project_case_demand.groupby(['Year','Mode']).sum()
                    induced_demand = project_case_demand - base_case_demand
                    induced_demand = induced_demand.clip(0)
                    change_in_induced_demand = induced_demand*(test_input/100)
                    new_project_case_demand = project_case_demand + change_in_induced_demand
                    new_project_case_demand = new_project_case_demand.droplevel('From mode')
                    new_project_case_demand = fpd.unstack(new_project_case_demand)
                    new_inputs = inputs.copy()
                    new_inputs['Project case demand by year'] = new_project_case_demand

                    result = do_cba(new_inputs,return_results=True)
            
            results[test_name] = result
    results = pd.DataFrame(results)
    results = results.T
    results = results.drop(['Present value of benefits','Present value of costs'],axis=1)

    
    return results
       

def sensitivity_tests(inputs:svs.Inputs):
    with st.expander('**Inputs**'):
        st.markdown('**Sensitivity test parameters**')
        cols = st.columns(2)
        with cols[0]:
            inputs.widget(
                st.data_editor,
                'Sensitivity tests',
                column_config = column_config['Sensitivity tests'])
    with st.expander('**Outputs**'):
        run = st.checkbox('Run sensitivity tests')
        if run:
            sensitivity_results = do_sensitivity_tests(inputs)
            st.dataframe(
                data=sensitivity_results,
                column_config=column_config['Sensitivity results'])
            return sensitivity_results



