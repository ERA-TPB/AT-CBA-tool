import streamlit as st

column_config = {
    'count' : {' ':st.column_config.NumberColumn(min_value=0)},
    'distance' : {' ':st.column_config.NumberColumn(min_value=0,format='%g km')},
    'money' : {' ':st.column_config.NumberColumn(min_value=0, format='dollar')},
    'percentage' : {' ':st.column_config.NumberColumn(min_value=0,format='%g%%')},
    'proportion' : {' ':st.column_config.NumberColumn(min_value=0,max_value=100,format='%g%%')},
    'years' : {' ':st.column_config.NumberColumn(min_value=0,format='%g years',step=1)},
    'money_round': {' ':st.column_config.NumberColumn(format='dollar',step=1)},

    'mode_count':{
        'Bicycle':st.column_config.NumberColumn(min_value=0),
        'e-Bike':st.column_config.NumberColumn(min_value=0),
        'e-Scooter':st.column_config.NumberColumn(min_value=0),
        'Pedestrian':st.column_config.NumberColumn(min_value=0)},

    'Costs by year':{
        'Capital cost':st.column_config.NumberColumn(min_value=0, format='dollar'),
        'Operating cost':st.column_config.NumberColumn(min_value=0, format='dollar')},
    
    'Average travel speed':{
        'On-road':st.column_config.NumberColumn(min_value=1,format='%g km/h'),
        'Bike lane':st.column_config.NumberColumn(min_value=1,format='%g km/h'),
        'Shared footpath':st.column_config.NumberColumn(min_value=1,format='%g km/h'),
        'Separated cycleway':st.column_config.NumberColumn(min_value=1,format='%g km/h')},
    
    'Relative risk':{
        'On-road':st.column_config.NumberColumn(min_value=0,format="%g%%"),
        'Bike lane':st.column_config.NumberColumn(min_value=0,format="%g%%"),
        'Shared footpath':st.column_config.NumberColumn(min_value=0,format="%g%%"),
        'Separated cycleway':st.column_config.NumberColumn(min_value=0,format="%g%%")},

    'Diversion rates':{
        'Bicycle':st.column_config.NumberColumn(min_value=0,max_value=100,format="%g%%"),
        'e-Bike':st.column_config.NumberColumn(min_value=0,max_value=100,format="%g%%"),
        'e-Scooter':st.column_config.NumberColumn(min_value=0,max_value=100,format="%g%%"),
        'Pedestrian':st.column_config.NumberColumn(min_value=0,max_value=100,format="%g%%")},

    'Sensitivity tests':{
        'Low':st.column_config.NumberColumn(format="%g%%"),
        'High':st.column_config.NumberColumn(format="%g%%")},
    
    'Sensitivity results':{
        'Net present value':st.column_config.NumberColumn(format='dollar',step=1),
        'Benefit Cost Ratio (1)':st.column_config.NumberColumn(format="%.1f"),
        'Benefit Cost Ratio (2)':st.column_config.NumberColumn(format="%.1f")
        }

}

