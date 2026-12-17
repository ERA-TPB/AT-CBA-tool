import streamlit as st
import pandas as pd

import streamlit_saves as svs
from column_config import column_config
from help_button import dialog_text_button
import calculations as calcs
from aggregation_matrix import df as aggregation_matrix
from data_explorer import data_explorer
import flat_pandas as fpd

def bold_columns_and_headers(df, columns, currency_format="${:,.2f}"):
    # Ensure columns is a list
    if isinstance(columns, str):
        columns = [columns]

    # Get column indices for header styling
    col_indices = [df.columns.get_loc(col) for col in columns]

    # Build header styles
    header_styles = [
        {
            "selector": f"th.col_heading.level0.col{idx}",
            "props": [("font-weight", "bold")]
        }
        for idx in col_indices
    ]

    return (
        df.style
        .format(currency_format, subset=df.select_dtypes("number").columns)
        .set_properties(subset=columns, **{"font-weight": "bold"})
        .set_table_styles(header_styles)
    )

def fill_per_trip_results_containers(
        results_containers,
        per_trip_benefits
        ):
    
    benefits_by_container = {
        'Travel time benefits':'Travel time',
        'Safety benefits':'Safety',
        'Health benefits':['Health system','Morbidity and mortality'],
        'Car externalities':['Decongestion','Environmental']
    }
    per_trip_benefits = fpd.unstack(per_trip_benefits)

    per_trip_benefits = per_trip_benefits[[
        'Travel time',
        'Safety',
        'Health system',
        'Morbidity and mortality',
        'Decongestion',
        'Environmental'
    ]]

    for container in benefits_by_container:
        with results_containers[container]:
            st.markdown('**Per-trip benefits**')
            st.dataframe(
                bold_columns_and_headers(per_trip_benefits,benefits_by_container[container]))

def fill_demand_container(
        inputs,
        elasticity_uplift,
        results_containers,
        base_case_demand,
        project_case_demand
):
    with results_containers['Demand']:
    
        if inputs['Project case demand input method'] == 'Elasticity':
            st.markdown('**Increase in traffic caused by project (from elasticity assumption)**')
            display_elasticity_uplift = elasticity_uplift.round(1)
            display_elasticity_uplift.name = ' '
            st.dataframe(
                display_elasticity_uplift,
                column_config=column_config['percentage'],
                width='content')
            st.divider()
        
        st.markdown('**Traffic**')
        cols = st.columns(3)
        with cols[0]:
            to_show = st.selectbox(
                label = 'Demand to show',
                options=['Combined','Base case','Project case'])
        if to_show == 'Base case':
            df = base_case_demand
        elif to_show == 'Project case':
            df = project_case_demand
        elif to_show == 'Combined':
            bc = base_case_demand.reset_index()
            bc['Case'] = 'Base case'
            pc = project_case_demand.reset_index()
            pc['Case'] = 'Project case'
            df = pd.concat([bc,pc])

            df = df.groupby(['Year','Case'])['Value'].sum()

        data_explorer(
            df,
            '_demand',
            table_format = st.column_config.NumberColumn(format='localized',step=1),
            default_vis='Line chart')


def fill_headline_results_container(
        results_containers,
        discounted_benefits:pd.Series,
        discounted_costs:pd.Series,
        results
):
    with results_containers['Headline results']:
        st.markdown('****Headline results****')
        cols = st.columns(3)
        i = 0
        for result in ['Benefit Cost Ratio (1)','Benefit Cost Ratio (2)']:
            with cols[i]:
                value = results[result]
                if value > 1:
                    colour = 'green'
                elif value <1:
                    colour = 'red'
                else:
                    colour = 'black'
                value = ':'+colour+'['+'{:.1f}'.format(value)+']'
                st.metric(label=result,value=value,format="%.1f",border=True)
                i += 1
        st.divider()
        with cols[i]:
            result = 'Net present value'
            value = results[result]
            if value > 0:
                colour = 'green'
            elif value < 0:
                colour = 'red'
            else:
                colour = 'black'
            value = ':'+colour+'['+"${:,d}".format(int(value))+']'
            st.metric(label=result,value=value,format="%.1f",border=True)
        
        cols = st.columns(2,gap='large')

        with cols[0]:
            st.markdown('**Discounted benefits**')
            benefits = discounted_benefits.groupby(level='Benefit').sum()
            benefits = benefits.sort_values(ascending=False)
            benefits = pd.concat([
                benefits,
                pd.Series([benefits.sum()], index=['Total Benefits'], name='Value'),
            ])
            st.dataframe(
                data=benefits.to_frame(name=' '),
                column_config=column_config['money_round'],
            )

        with cols[1]:
            st.markdown('**Discounted costs**')
            costs = discounted_costs.groupby(level='Cost type').sum()
            costs = costs.sort_values(ascending=False)
            costs = pd.concat([
                costs,
                pd.Series([costs.sum()], index=['Total Costs'], name='Value'),
            ])
            st.dataframe(
                data=costs.to_frame(name=' '),
                column_config=column_config['money_round'],
            )


def fill_detailed_resutls_container(
        results_containers,
        discounted_benefits,
        discounted_costs
):
    with results_containers['Detailed results']:
        metric = st.selectbox('Display',['Benefits','Costs'])
        if metric == 'Benefits':
            df = discounted_benefits.reorder_levels(['Year','Benefit','Mode','From mode'])
            data_explorer(
                df,
                '_benefits',
                table_format=st.column_config.NumberColumn(format='dollar',step=1),
                default_vis='Stacked bar chart'
            )

        elif metric == 'Costs':
            data_explorer(
                discounted_costs,
                '_costs',
                table_format=st.column_config.NumberColumn(format='dollar',step=1)
            )



def do_cba(
        inputs:svs.Inputs,
        results_containers = None,
        return_results = False,
        return_flows = False,
        input_warnings = False)->dict|None:
    '''
    Calculates CBA results.
    If dict of st.containers() is provided as results_containers,
    will fill those interface sections with interface elements displaying
    results.
    '''

    if results_containers is not None:
        fill_results_containers = True
    else:
        fill_results_containers = False
    
    flat_inputs = calcs.flatten_inputs(inputs)

    per_trip_benefits = calcs.calculate_per_trip_benefits(flat_inputs)
    
    if fill_results_containers:
        fill_per_trip_results_containers(results_containers, per_trip_benefits)

    elasticity_uplift = calcs.calculate_demand_uplift_from_elasticity(flat_inputs,per_trip_benefits)
    
    base_case_demand = calcs.calculate_base_case_demand(flat_inputs)

    project_case_demand = calcs.calculate_project_case_demand(
        flat_inputs,
        base_case_demand,
        elasticity_uplift,
        warn_if_less_than_base=input_warnings)

    if fill_results_containers:
        fill_demand_container(inputs,elasticity_uplift,results_containers,base_case_demand,project_case_demand)

    benefits = calcs.multiply_benefits_by_demand(flat_inputs,per_trip_benefits,project_case_demand,aggregation_matrix)
    
    costs = calcs.get_cost_by_year(flat_inputs)

    discounted_benefits = calcs.apply_discount_rate(flat_inputs,benefits)
    
    discounted_costs = calcs.apply_discount_rate(flat_inputs,costs)

    results = calcs.calculate_CBA_results(discounted_costs,discounted_benefits)

    st.session_state['results'] = results
    st.session_state['discounted_benefits'] = discounted_benefits
    st.session_state['discounted_costs'] = discounted_costs
    
    if fill_results_containers:
        fill_headline_results_container(results_containers,discounted_benefits,discounted_costs,results)
        fill_detailed_resutls_container(results_containers,discounted_benefits,discounted_costs)
    
    if return_results and not return_flows:
        
        return results

    
    if return_flows:
        output = {}
        output['discounted costs'] = discounted_costs
        output['discounted benefits'] = discounted_benefits
        output['per trip benefits'] = per_trip_benefits
        output['project case demand'] = project_case_demand
        output['base case demand'] = base_case_demand
        if return_results:
            output['results'] = results
        return output








