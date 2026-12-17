import streamlit as st
import pandas as pd
import flat_pandas as fpd


def data_explorer(
        df:pd.DataFrame | pd.Series,
        key:str = 'data_explorer',
        table_format:str = None,
        default_vis:str = None,
):
    '''
    Render an interactive table or chart for exploring a pandas object.

    ``data_explorer`` provides a Streamlit widget that lets the user switch
    between a tables and several chart types.  It is intended for
    pandas objects with named index levels, including Series with a
    ``MultiIndex``.

    Parameters
    ----------
    df : pandas.DataFrame or pandas.Series
        Data to display. Named index levels are used as the available table dimensions
        and chart axes.
    key : str, default='data_explorer'
        Prefix used for Streamlit widget keys. Set this if multiple data_explorers
        are used in an app.
    table_format : object or None, default=None
        Optional Streamlit column configuration passed to ``st.dataframe`` for
        each displayed value column.  For example, a
        ``st.column_config.NumberColumn`` can set currency formatting or a
        step size.
    default_vis : str or None, default=None
        Visualization to select first in the **Show as** dropdown.  Supported
        values are ``'Table'``, ``'Bar chart'``, ``'Line chart'``,,
        ``'Stacked bar chart'``, and ``'Area chart'``.  The value is moved to
        the start of the display-type options.

    Returns
    -------
    None
        This function renders controls and output directly in the current
        Streamlit container.  It does not return the filtered or aggregated
        data or the selected visualization.

    Widget behavior
    ---------------
    **Table view**
        Presents **Columns** and **Rows** multiselect controls containing the
        named index levels.  Columns selected in **Columns** are unstacked,
        and the resulting DataFrame is sorted by index.  Remaining levels
        selected in **Rows** are grouped and summed.  If no rows remain, the
        data are collapsed into a single display row (or a one-column display
        depending on DataFrame shape).

    **Chart views**
        Presents **Horizontal** and **Colours** selectboxes.  **Horizontal**
        chooses the index level used as the chart axis.  **Colours** chooses
        an optional remaining index level to unstack into separate series.
        The data are then grouped by the horizontal level and summed.

    Notes
    -----
    - Aggregation uses ``sum`` for table rows and chart grouping.  Missing
      values, therefore, follow pandas' and Streamlit's normal sum/chart
      behavior.
    - In table view, the first dimension is selected as a column by default;
      in chart view, the first dimension is selected as the horizontal axis.

    Examples
    --------
    >>> data_explorer(
    ...     data,
    ...     key="demand_explorer",
    ...     default_vis="Line chart",
    ...     table_format=st.column_config.NumberColumn(format="localized", step=1),
    ... )
    '''
    if isinstance(df, pd.Series):
        df = fpd.flatten(df)

    if len(df.columns) > 1:
        df = fpd.flatten(df)
    
    display_types = ['Table','Bar chart','Line chart','Stacked bar chart','Area chart']
    if default_vis is not None:
        display_types.remove(default_vis)
        display_types.insert(0,default_vis)

    display_type = st.selectbox(
        'Show as',
        display_types,
        key=key+'1',
        width=400)

    dimensions = list(df.index.names)
    if display_type == 'Table':
        cols = st.columns(3)
        column = cols[0].multiselect('Columns',dimensions,default=dimensions[0],key=key+'2')
        row_options = [i for i in dimensions if i not in column]
        if len(row_options)>0:
            row = cols[1].multiselect('Rows',row_options,default=row_options[0],key=key+'3')
        else:
            row = []

        if len(column) > 0:
            df = fpd.unstack(df,level=column)
            df = df.sort_index()

        if len(row) > 0:
            df = df.groupby(level=row).sum()
            df = df.sort_index(axis=1)
        else:
            if df.ndim == 2:
                df = pd.DataFrame(df.sum()).T
                df.index = ['']
            else:
                new_df = pd.DataFrame()
                new_df[''] = df
                df = new_df.T

        column_config = {}
        if table_format is not None:
            for column_idx in list(range(len(df.columns))):
                column_config[column_idx+df.index.nlevels] = table_format

        st.dataframe(df,column_config=column_config)

    if display_type in ['Bar chart','Stacked bar chart','Line chart','Area chart']:
        cols = st.columns(3)
        horizontal = cols[0].selectbox('Horizontal',dimensions,key=key+'4')
        colours = cols[1].selectbox('Colours',[i for i in dimensions if i != horizontal]+[None],key=key+'5')

        if colours is not None:
            df = fpd.unstack(df,level=colours)
        
        df = df.groupby(level=horizontal).sum()

        if display_type == 'Bar chart':
            st.bar_chart(df,stack=False)
        elif display_type == 'Stacked bar chart':
            st.bar_chart(df)
        elif display_type == 'Line chart':
            try:
                if (df.index<10000).all():
                    df.index = df.index.astype(str)
            except:
                pass
            st.line_chart(df)
        elif display_type == 'Area chart':
            if (df.index<10000).all():
                df.index = df.index.astype(str)
            st.area_chart(df,stack=True)



