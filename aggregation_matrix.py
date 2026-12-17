import pandas as pd

'''
See Table 3 in https://australasiantransportresearchforum.org.au/wp-content/uploads/2022/05/ATRF_2023_Paper_96.pdf
'''

columns = ['From car','From transit','From other routes','New trips','Existing']
index = [
    'Travel time',
    'Safety',
    'Health system',
    'Morbidity and mortality',
    'Decongestion',
    'Environmental'
    ]

data = [
    [0.5,0.5,0.5,0.5,1],
    [0.5,0.5,0.5,0.5,1],
    [1,1,1,1,0],
    [0,0,0,0,0],
    [1,0,0,0,0],
    [1,0,0,0,0]
    ]

df = pd.DataFrame(
    data = data,
    index = index,
    columns = columns
)

df.index.name = 'Benefit'
df.columns.name = 'From mode'