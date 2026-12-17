import streamlit as st

from pathlib import Path

def dialog_text_button(
        text_file_name,
        file_extension = '.txt',
        button_text:str = 'Help',
        type:str = 'tertiary',
        icon:str = ":material/help_center:",
        text_folder:str = 'help',
        heading:str = None,
        *args,
        **kwargs):
    '''
    Wrapper for st.button and st.dialog.

    On button press ,calls st.dialog and displays test in file at path 
    text_folder/text_file_name

    Defaults to a 'Help' button reading text from files in help/
    '''
       
    if st.button(
        label = button_text,
        type = type,
        icon = icon,
        key = '_dialogues_'+text_folder+'_'+text_file_name
        ):
        text_path = Path(__file__).resolve().parent / text_folder / (text_file_name+file_extension)
        try:
            with open(text_path, encoding='utf-8') as p:
                text = p.read()

        except KeyError:
            st.warning('Text missing for help with '+text_file_name)
            return None
        dialog_text(text_file_name,text)

def dialog_text(heading,text):
    @st.dialog(heading,width='large')
    def inner_dialog_text(inner_text):
        st.markdown(inner_text)
    
    inner_dialog_text(inner_text=text)