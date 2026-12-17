import pandas as pd
import streamlit as st
import copy

import streamlit_saves as svs

import flat_pandas as fpd
from axis_names import axis_names

def flatten_inputs(inputs:svs.Inputs):
    '''
    Transform inputs into flat formats for calculation.
    3-d tables are flattened into 2-d tables with a multiindex
    All tables have their index(es) named
    Single inputs are converted to floats
    '''
    flat_inputs = {}
    for input_name in inputs:
        this_input = inputs[input_name]
        if isinstance(this_input, pd.DataFrame):
            if this_input.shape == (1, 1):
                flat_input = fpd.get_value(this_input)
            else:
                index_names = axis_names.get(input_name)
                flat_input = fpd.melt(this_input, index_names=index_names)
                if index_names is None and isinstance(flat_input, pd.Series):
                    raise ValueError('Axis name not defined for ' + input_name)
            flat_inputs[input_name] = flat_input
        else:
            flat_inputs[input_name] = copy.deepcopy(this_input)
    
    return flat_inputs

def calculate_effective_change_in_infra(
        flat_inputs,
        constrain_to_trip_distance=True,
        ) -> pd.Series:
    '''
    Subtract project case infrastructure from base case infrastructure (by mode)

    If trip distance for a mode is greater than the total infrastructure length,
    effective change in infra may be nonsensical. Set constrain_to_trip_distance = True
    to scale total infrastructure change to total trip length
    '''
    change_in_distances = (
        flat_inputs['Project case infrastructure']
        - flat_inputs['Base case infrastructure']
    )

    if constrain_to_trip_distance:
        base_infra_total = flat_inputs['Base case infrastructure'].sum()
        infra_scale_factor = fpd.divide(
            base_infra_total,
            flat_inputs['Average trip length'],
        ).clip(lower=1)
        effective_change_in_distances = fpd.divide(
            change_in_distances,
            infra_scale_factor,
        )
    else:
        effective_change_in_distances = change_in_distances

    return effective_change_in_distances

def calculate_travel_time_benefits(
        flat_inputs:dict,
        change_in_distances:pd.Series,
        )-> pd.Series:
    '''
    Multiply effective infrastructure change by surface-specific travel speed,
    then by travel-time value and transport trip proportion (by mode).
    '''
    value_of_time = flat_inputs['Value of travel time']
    speed = flat_inputs['Average travel speed']

    change_in_time = fpd.divide(change_in_distances, speed)
    change_in_value = fpd.multiply(change_in_time, value_of_time)
    change_in_value = change_in_value.groupby(level='Mode').sum()

    per_trip_benefit = change_in_value * -1
    per_trip_benefit = fpd.multiply(
        per_trip_benefit,
        flat_inputs['Transport trip proportion'],
    )
    per_trip_benefit = fpd.divide(per_trip_benefit, 100)

    return per_trip_benefit


def calculate_safety_benefits(
        flat_inputs:dict,
        change_in_distances:pd.Series,
        )-> pd.Series:
    '''Multiply effective infrastructure change by surface-specific safety costs.'''

    cost_by_surface = fpd.multiply(
        flat_inputs['Base crash costs'],
        flat_inputs['Relative risk'],
    )
    cost_by_surface = fpd.divide(cost_by_surface, 100)

    change_in_costs = fpd.multiply(change_in_distances, cost_by_surface)
    change_in_costs = change_in_costs.groupby(level='Mode').sum()

    per_trip_benefit = change_in_costs * -1

    return per_trip_benefit


def per_km_benefit(
        flat_inputs:dict,
        per_km_rate_input,
        )-> pd.Series:
    '''Multiply trip lengths by a per-km cost'''
    return fpd.multiply(
        flat_inputs['Average trip length'],
        flat_inputs[per_km_rate_input],
    )


def calculate_per_trip_benefits(flat_inputs):
    change_in_distances = calculate_effective_change_in_infra(flat_inputs)

    benefit_names = [
        'Travel time',
        'Safety',
        'Health system',
        'Morbidity and mortality',
        'Decongestion',
        'Environmental',
    ]

    benefits = [
        calculate_travel_time_benefits(flat_inputs, change_in_distances),
        calculate_safety_benefits(flat_inputs, change_in_distances),
        per_km_benefit(flat_inputs, 'Health system costs'),
        per_km_benefit(flat_inputs, 'Morbidity and mortality costs'),
        per_km_benefit(flat_inputs, 'Decongestion benefits'),
        per_km_benefit(flat_inputs, 'Environmental benefits'),
    ]

    modes = flat_inputs['Average trip length'].index
    values = []
    for mode in modes:
        for benefit in benefits:
            values.append(float(benefit.loc[mode]))

    index = pd.MultiIndex.from_product(
        [modes, benefit_names],
        names=['Mode', 'Benefit'],
    )
    return pd.Series(values, index=index, name='Value')

def calculate_demand_uplift_from_elasticity(
        flat_inputs:dict,
        per_trip_benefits:pd.Series,
        ) -> pd.Series:
    '''
    Calculate base and project case trip cost for each mode, then apply
    the input elasticity to calculate an induced demand percentage.
    '''

    if flat_inputs['Project case demand input method'] == 'Elasticity':
        base_case_infra = flat_inputs['Base case infrastructure'].copy()

        surrounding_distance = (
            flat_inputs['Average trip length']
            - base_case_infra.sum()
        )

        # If a trip is shorter than the total base-case infrastructure,
        # scale the infrastructure proportionately to the trip length.
        trip_less_than_infra = surrounding_distance.clip(upper=0)
        surrounding_distance = surrounding_distance.clip(lower=0)
        trip_scaling = 1 - fpd.divide(
            trip_less_than_infra,
            flat_inputs['Average trip length'],
        )

        scaled_base_case_infra = fpd.divide(
            base_case_infra,
            trip_scaling,
        )
        surrounding_infra = fpd.multiply(
            surrounding_distance,
            fpd.divide(flat_inputs['Surrounding infrastructure'], 100),
        )
        total_trip_infra = scaled_base_case_infra + surrounding_infra

        base_case_travel_time = fpd.divide(
            total_trip_infra,
            flat_inputs['Average travel speed'],
        )
        base_case_travel_time = base_case_travel_time.groupby(level='Mode').sum()

        base_case_tt_cost = fpd.multiply(
            flat_inputs['Value of travel time'],
            base_case_travel_time,
        )
        base_case_tt_cost = fpd.multiply(
            base_case_tt_cost,
            flat_inputs['Transport trip proportion'],
        )
        base_case_tt_cost = fpd.divide(base_case_tt_cost, 100)

        cost_by_surface = fpd.multiply(
            flat_inputs['Base crash costs'],
            flat_inputs['Relative risk'],
        )
        cost_by_surface = fpd.divide(cost_by_surface, 100)
        base_case_safety_cost = fpd.multiply(
            total_trip_infra,
            cost_by_surface,
        )
        base_case_safety_cost = base_case_safety_cost.groupby(level='Mode').sum()

        base_case_cost = base_case_tt_cost + base_case_safety_cost

        tt_benefits = per_trip_benefits.xs('Travel time', level='Benefit')
        safety_benefits = per_trip_benefits.xs('Safety', level='Benefit')
        project_case_cost_change = tt_benefits + safety_benefits

        pct_decrease_in_cost = fpd.divide(
            project_case_cost_change,
            base_case_cost,
        )
        elasticity_uplift = fpd.multiply(
            flat_inputs['Generalised cost elasticty of demand'],
            pct_decrease_in_cost,
        )
        elasticity_uplift = elasticity_uplift * 100

        return elasticity_uplift

    return None

def calculate_base_case_demand(
        flat_inputs:dict,
        )-> pd.Series:
    
    '''Return base-case demand as a named-index Series.'''

    if flat_inputs['Base case demand input method'] == 'Simple':
        opening_year = int(flat_inputs['Opening year'])
        opening_demand = flat_inputs['Opening year demand']
        growth = flat_inputs['Demand growth']

        values = []
        for year in flat_inputs['Operating years']:
            years_since_open = int(year) - opening_year
            year_demand = fpd.multiply(
                opening_demand,
                (1 + fpd.divide(growth, 100)) ** years_since_open,
            )
            for mode in year_demand.index:
                values.append((int(year), mode, float(year_demand.loc[mode])))

        index = pd.MultiIndex.from_tuples(
            [(value[0], value[1]) for value in values],
            names=['Year', 'Mode'],
        )
        base_case_demand = pd.Series(
            [value[2] for value in values],
            index=index,
            name='Value',
        )

    elif flat_inputs['Base case demand input method'] == 'By year':
        base_case_demand = flat_inputs['Base case demand by year'].copy()

    else:
        raise ValueError(
            'Unknown base case demand input method: '
            + str(flat_inputs['Base case demand input method'])
        )

    return base_case_demand


def calculate_project_case_demand(
        flat_inputs:dict,
        base_case_demand:pd.Series,
        elasticity_uplift:pd.Series,
        warn_if_less_than_base=False,
        ) -> pd.Series:
    '''
    Return project-case demand, including diversion source.

    Base-case demand is assigned the 'Existing' diversion source.
    '''
    method = flat_inputs['Project case demand input method']

    if method == 'Uplift %':
        uplift_rates = fpd.divide(flat_inputs['Demand uplift'], 100)
        induced_demand = fpd.multiply(base_case_demand, uplift_rates)

    elif method == 'Elasticity':
        if elasticity_uplift is None:
            raise ValueError('Elasticity uplift is required for elasticity demand')
        uplift_rates = fpd.divide(elasticity_uplift, 100)
        induced_demand = fpd.multiply(base_case_demand, uplift_rates)

    elif method == 'By year':
        project_by_year = flat_inputs['Project case demand by year']
        induced_demand = project_by_year - base_case_demand
        if (induced_demand < 0).any():
            if warn_if_less_than_base:
                st.warning(
                    'Input project case demand is less than base case demand. '
                    'Project case demand has been adjusted'
                )
            induced_demand = induced_demand.clip(lower=0)

    else:
        raise ValueError(
            'Unknown project case demand input method: ' + str(method)
        )

    if method != 'By year':
        demand_ramp_up_period = int(flat_inputs['Demand ramp-up period'])
        if demand_ramp_up_period > 0:
            opening_year = int(flat_inputs['Opening year'])
            for year in range(demand_ramp_up_period):
                ramp_year = opening_year + year
                weight = (year + 1) / (demand_ramp_up_period + 1)
                if 'Year' in induced_demand.index.names:
                    year_mask = induced_demand.index.get_level_values('Year') == ramp_year
                    induced_demand = induced_demand.copy()
                    induced_demand.loc[year_mask] *= weight

    diversion_rates = fpd.divide(flat_inputs['Diversion rates'], 100)
    induced_demand = fpd.multiply(induced_demand, diversion_rates)

    existing_demand = base_case_demand.copy()
    existing_tuples = [
        (year, mode, 'Existing', float(existing_demand.loc[(year, mode)]))
        for year, mode in existing_demand.index
    ]
    existing_index = pd.MultiIndex.from_tuples(
        [(year, mode, 'Existing') for year, mode, _, _ in existing_tuples],
        names=['Year', 'Mode', 'From mode'],
    )
    existing_series = pd.Series(
        [value[3] for value in existing_tuples],
        index=existing_index,
        name='Value',
    )

    project_case_demand = pd.concat([induced_demand, existing_series])
    project_case_demand = project_case_demand.sort_index()
    project_case_demand.name = 'Value'

    return project_case_demand

def multiply_benefits_by_demand(
        flat_inputs:dict,
        per_trip_benefits:pd.Series,
        project_case_demand:pd.Series,
        aggregation_matrix:pd.DataFrame,
        ) -> pd.Series:
    '''
    Multiply per-trip benefits by demand and apply the diversion aggregation matrix.
    '''
    benefit_matrix = fpd.melt(aggregation_matrix)

    if flat_inputs['Treat morbidity and mortality costs as'] == 'Unperceived':
        benefit_matrix = benefit_matrix.copy()
        if 'Existing' in benefit_matrix.index:
            benefit_matrix.loc[('Morbidity and mortality', 'Existing')] = 0
        benefit_matrix.loc[('Morbidity and mortality', 'From car')] = 1

    by_diversion_source = fpd.multiply(per_trip_benefits, benefit_matrix)
    benefits = fpd.multiply(by_diversion_source, project_case_demand)

    return benefits


def get_cost_by_year(flat_inputs:dict) -> pd.Series:
    '''Return costs by year as a named-index Series.'''
    if flat_inputs['Cost input method'] == 'Simple':
        project_costs = flat_inputs['Project costs']
        per_year_capital_cost = (
            project_costs.loc['Total capital cost']
            / min(flat_inputs['Construction period'], 1.0)
        )

        values = []
        for year in flat_inputs['Assessment years']:
            capital_cost = 0.0
            if int(year) == int(flat_inputs['Assessment years'][0]):
                capital_cost = float(per_year_capital_cost)
            values.append((int(year), 'Capital cost', capital_cost))

        opening_year = int(flat_inputs['Opening year'])
        annual_cost = float(project_costs.loc['Annual operating cost'])
        cost_increase = flat_inputs['Annual operating cost increase']
        for year in flat_inputs['Operating years']:
            years_since_open = int(year) - opening_year
            operating_cost = annual_cost * (1 + cost_increase / 100) ** years_since_open
            values.append((int(year), 'Operating cost', operating_cost))

        index = pd.MultiIndex.from_tuples(
            [(year, cost_type) for year, cost_type, _ in values],
            names=['Year', 'Cost type'],
        )
        costs = pd.Series(
            [value for _, _, value in values],
            index=index,
            name='Value',
        )

    elif flat_inputs['Cost input method'] == 'By year':
        costs = flat_inputs['Costs by year'].copy()

    else:
        raise ValueError(
            'Unknown cost input method: ' + str(flat_inputs['Cost input method'])
        )

    return costs


def apply_discount_rate(
        flat_inputs:dict,
        undiscounted_flows:pd.Series,
        ) -> pd.Series:
    base_year = int(flat_inputs['Base year'])
    discount_rate = flat_inputs['Discount rate']

    if isinstance(undiscounted_flows.index, pd.MultiIndex):
        if 'Year' not in undiscounted_flows.index.names:
            raise ValueError('Discounted flows must include a named Year index level')
        flow_years = undiscounted_flows.index.get_level_values('Year')
    elif undiscounted_flows.index.name == 'Year':
        flow_years = undiscounted_flows.index
    else:
        raise ValueError('Discounted flows must include a named Year index')

    discount_factors = pd.Series(
        [(1.0 + discount_rate / 100) ** (int(year) - base_year) for year in flow_years],
        index=undiscounted_flows.index,
        name='Discount factor',
    )
    return fpd.divide(undiscounted_flows, discount_factors)


def calculate_CBA_results(
        discounted_costs:pd.Series,
        discounted_benefits:pd.Series,
        ) -> dict:
    benefits = discounted_benefits.sum()
    opex = discounted_costs.xs('Operating cost', level='Cost type').sum()
    capex = discounted_costs.xs('Capital cost', level='Cost type').sum()

    NPV = benefits - opex - capex
    BCR1 = benefits / (opex + capex)
    BCR2 = (benefits - opex) / capex

    return {
        'Present value of benefits': float(benefits),
        'Present value of costs': float(opex + capex),
        'Net present value': float(NPV),
        'Benefit Cost Ratio (1)': float(BCR1),
        'Benefit Cost Ratio (2)': float(BCR2),
    }