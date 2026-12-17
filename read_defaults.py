import pandas as pd
import streamlit as st

from pathlib import Path
import datetime
import time

from indexed_inputs import indexed_inputs

root_path = Path(__file__).resolve().parent
defaults_path = root_path / 'defaults'
indexes_path = root_path / 'index'

def index_defaults(
        prices_date:datetime.datetime,
        defaults
        )->dict[pd.DataFrame]:
    '''
    Indexes defaults to prices_date:
    - for inputs listed in indexed_inputs.py
    - based on index values in csvs in /index
    '''
    indexes = {}
    files = indexes_path.glob('*.csv')
    for file in files:
        df = pd.read_csv(file,index_col=0,parse_dates=True,date_format='%d/%m/%Y')
        name = file.stem
        indexes[name] = df

    for input in indexed_inputs:
        index_name = indexed_inputs[input][0]
        index = indexes[index_name]
        # index['base date'] = base_date
        index['date_diff'] = abs(index.index - pd.to_datetime(prices_date))
        closest_date = index['date_diff'].idxmin()
        current_index = index.loc[closest_date,'Value']
        original_base_date = pd.to_datetime(indexed_inputs[input][1])
        original_index = index.loc[original_base_date,'Value']
        factor = current_index/original_index
        defaults[input] = defaults[input]*factor
        if pd.to_datetime(prices_date) > index.index.max():
            st.warning((
                'Base price date has been set to a date after '
                +str(closest_date)[:-9]
                +' (the final date for which there is data in the relevant price index). '
                +input
                +' has been indexed to this date instead.'))
            time.sleep(5)
    return defaults
        



def read_defaults(prices_date)->dict[pd.DataFrame]:
    '''
    Reads defaults from csvs in /defaults, and indexes them to the prices_date.
    '''
    defaults = {}
    defaults['dimensions'] = {}
    for name in ['by_mode.csv','by_surface.csv']:
        table = pd.read_csv(defaults_path/name,index_col=0)
        duplicate_suffix = table.columns.to_series().str.extract(r'^(.*)\.\d+$', expand=False)
        table.columns = [
            duplicate_suffix.iloc[i]
            if pd.notna(duplicate_suffix.iloc[i])
            else column
            for i, column in enumerate(table.columns)
        ]
        table = table.loc[:, ~table.columns.duplicated()]
        for col in table.columns:
            these_defaults = table[[col]].copy()
            these_defaults = these_defaults.rename({these_defaults.columns[0]: ' '}, axis=1)
            try:
                these_defaults[' '] = these_defaults[' '].astype(float)
            except:
                pass
            defaults[col] = these_defaults
            # axis = name[3:-4]
            # axis_names[col] = axis[0].upper()+axis[1:]
    
    params = pd.read_csv(defaults_path/'parameters.csv',index_col=0)
    for i in range(len(params)):
        row = params.iloc[[i]]
        row = row.rename({row.columns[0]: ' '}, axis=1)
        try:
            row[' '] = row[' '].astype(float)
            defaults[row.index[0]] = row
        except:
            defaults[row.index[0]] = str(row[' '].iloc[0])

    names = {
        'project_cost.csv':'Project costs',
        'relative_risk.csv':'Relative risk',
        'speed.csv':'Average travel speed',
        'diversion.csv':'Diversion rates',
        'sensitivity_tests.csv':'Sensitivity tests'
        }

    for name in names:
        this_default = pd.read_csv(defaults_path/name,index_col=0)
        try:
            this_default = this_default.astype(float)
        except:
            pass
        if names[name] == 'Project costs' and len(this_default.columns) == 1:
            this_default = this_default.rename(columns={this_default.columns[0]: ' '})
        defaults[names[name]] = this_default
    
    defaults = index_defaults(prices_date,defaults)
    
    return defaults