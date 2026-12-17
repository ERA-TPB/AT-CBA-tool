import pandas as pd


value_name = 'Value'


def melt(df: pd.DataFrame, index_names=None) -> pd.Series:
    '''Convert a DataFrame to a scalar or named-index Series.'''
    if not isinstance(df, pd.DataFrame):
        return df

    if df.shape == (1, 1):
        return df.iloc[0, 0]

    if len(df.columns) == 1:
        output = df.iloc[:, 0].copy()
        output.name = value_name
        if index_names is not None:
            if isinstance(index_names, str):
                index_names = [index_names]
            if len(index_names) == output.index.nlevels:
                output.index.names = index_names
        return output

    output = df.stack(future_stack=True)
    output.name = value_name

    if index_names is not None:
        if isinstance(index_names, str):
            index_names = [index_names]
        if len(index_names) == output.index.nlevels:
            output.index.names = index_names

    return output


def unstack(df: pd.Series | pd.DataFrame, *args, **kwargs):
    '''Convert a Series to a display DataFrame, or pass a DataFrame through.'''
    if isinstance(df, pd.Series):
        return df.unstack(*args, **kwargs)

    if isinstance(df, pd.DataFrame):
        output = df.unstack(*args, **kwargs)
        if isinstance(output, pd.DataFrame) and output.ndim == 2:
            return output.droplevel(0, 1)
        return output

    return df


def get_value(input_value):
    '''Return a scalar from a 1x1 DataFrame, single-value Series or scalar.'''
    if isinstance(input_value, pd.DataFrame):
        if input_value.size != 1:
            raise ValueError('get_value requires exactly one value')
        return input_value.iloc[0, 0]
    if isinstance(input_value, pd.Series):
        if len(input_value) != 1:
            raise ValueError('get_value requires exactly one value')
        return input_value.iloc[0]
    return input_value


def _to_series(value) -> pd.Series:
    if isinstance(value, pd.Series):
        return value
    if isinstance(value, pd.DataFrame):
        return melt(value)
    return pd.Series([value])


def _index_names(series: pd.Series) -> list[str]:
    if isinstance(series.index, pd.MultiIndex):
        return [name for name in series.index.names if name is not None]
    if series.index.name is not None:
        return [series.index.name]
    return []


def _level_values(series: pd.Series, name: str) -> pd.Index:
    if isinstance(series.index, pd.MultiIndex):
        return series.index.get_level_values(name).unique()
    return series.index.unique()


def _combine(left, right, operation) -> pd.Series:
    '''Generic function to broadcast Series with named multi-index levels'''
    left_series = _to_series(left)
    right_series = _to_series(right)

    left_names = _index_names(left_series)
    right_names = _index_names(right_series)

    if not left_names and len(left_series) == 1:
        return operation(left_series.iloc[0], right_series)
    if not right_names and len(right_series) == 1:
        return operation(left_series, right_series.iloc[0])

    dimensions = []
    for name in left_names + right_names:
        if name not in dimensions:
            dimensions.append(name)

    dimension_values = {}
    for name in left_names:
        dimension_values[name] = _level_values(left_series, name)
    for name in right_names:
        if name not in dimension_values:
            dimension_values[name] = _level_values(right_series, name)

    target = pd.MultiIndex.from_product(
        [dimension_values[name] for name in dimensions],
        names=dimensions,
    )

    left_frame = left_series.rename(value_name).reset_index()
    right_frame = right_series.rename(value_name).reset_index()

    left_result = target.to_frame(index=False).merge(left_frame, how='left', on=left_names)
    right_result = target.to_frame(index=False).merge(right_frame, how='left', on=right_names)

    result = operation(left_result[value_name], right_result[value_name])

    output = target.to_frame(index=False)
    output[value_name] = result.values
    output = output.set_index(dimensions)
    return pd.Series(output[value_name], name=value_name)


def multiply(left, right) -> pd.Series:
    '''
    Cross-multiply two Series with different, named indexes. Broadcasts indexes and
    index names into 2-level Multi-index
    '''
    return _combine(left, right, lambda left_value, right_value: left_value * right_value)


def divide(left, right) -> pd.Series:
    '''
    "Cross-divide" two Series with different, named indexes. Broadcasts indexes and
    index names into 2-level Multi-index
    '''
    return _combine(left, right, lambda left_value, right_value: left_value / right_value)


def flatten(df):
    '''Convert a named-index Series to a one-column DataFrame for display.'''
    if isinstance(df, pd.Series):
        return df.to_frame(name=value_name)
    if isinstance(df, pd.DataFrame):
        return df.copy()
    return df