import streamlit as st

import streamlit_saves as svs
from column_config import column_config
from help_button import dialog_text_button


def discount_rate(inputs:svs.Inputs):
    cols = st.columns(3)
    with cols[0]:
        st.markdown('**Discount rate**')
        inputs.widget(
            st.data_editor,
            'Discount rate',
            column_config = column_config['percentage']
        )