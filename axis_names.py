axis_names = {
    'Project costs' : 'Cost type',
    'Relative risk' : ['Mode','Surface'],
    'Average travel speed' : ['Mode','Surface'],
    'Diversion rates' : ['From mode','Mode'],
    'Costs by year' : ['Year','Cost type'],
    'Base case demand by year':['Year','Mode'],
    'Project case demand by year':['Year','Mode'],
    'Sensitivity tests': ['Sensitivity','Test']
}

by_mode =[
    'Opening year demand',
    'Demand growth',
    'Demand uplift',
    'Generalised cost elasticty of demand',
    'Transport trip proportion',
    'Base crash costs',
    'Average trip length',
    'Health system costs',
    'Morbidity and mortality costs']

by_surface =[
    'Base case infrastructure',
    'Project case infrastructure',
    'Surrounding infrastructure',
]

for key in by_mode:
    axis_names[key] = 'Mode'
for key in by_surface:
    axis_names[key] = 'Surface'