import pandas as pd
import flat_pandas as fpd


one_column = pd.DataFrame(
    {'Value': [10.0, 20.0]},
    index=pd.Index(['Walking', 'Cycling'], name='Mode'),
)
mode_series = fpd.melt(one_column, index_names='Mode')
assert isinstance(mode_series, pd.Series)
assert mode_series.index.name == 'Mode'
pd.testing.assert_series_equal(mode_series, pd.Series([10.0, 20.0], index=pd.Index(['Walking', 'Cycling'], name='Mode'), name='Value'))

wide = pd.DataFrame(
    [[2.0, 3.0], [4.0, 5.0]],
    index=pd.Index(['Walking', 'Cycling'], name='Mode'),
    columns=pd.Index(['On-road', 'Off-road'], name='Surface'),
)
wide_series = fpd.melt(wide, index_names=['Mode', 'Surface'])
assert isinstance(wide_series, pd.Series)
assert wide_series.index.names == ['Mode', 'Surface']

mode_factor = pd.Series([2.0, 3.0], index=pd.Index(['Walking', 'Cycling'], name='Mode'), name='Value')
surface_factor = pd.Series([10.0, 20.0], index=pd.Index(['On-road', 'Off-road'], name='Surface'), name='Value')

multiplied = fpd.multiply(mode_factor, surface_factor)
assert multiplied.index.names == ['Mode', 'Surface']
assert len(multiplied) == 4
assert multiplied.loc[('Walking', 'On-road')] == 20.0
assert multiplied.loc[('Cycling', 'Off-road')] == 60.0

divided = fpd.divide(mode_factor, surface_factor)
assert divided.index.names == ['Mode', 'Surface']
assert divided.loc[('Walking', 'On-road')] == 0.2
assert divided.loc[('Cycling', 'Off-road')] == 0.15

print('flat_pandas Series utilities passed')
