import streamlit as st
import pandas as pd

import copy
import json
from datetime import date, datetime, timedelta
import re
import unicodedata
from pathlib import PureWindowsPath


FORMAT_NAME = 'at-cba-save'
FORMAT_VERSION = 1


class SaveFormatError(ValueError):
    '''Raised when an AT-CBA save is invalid.'''


def encode_value(value):
    if isinstance(value, pd.DataFrame):
        frame = value.copy()
        dtypes = {str(column): str(dtype) for column, dtype in frame.dtypes.items()}
        return {
            'type': 'dataframe',
            'data': frame.astype(object).where(pd.notna(frame), None).values.tolist(),
            'index': encode_value(frame.index.tolist()),
            'index_names': encode_value(frame.index.names),
            'columns': encode_value(frame.columns.tolist()),
            'columns_names': encode_value(frame.columns.names),
            'dtypes': dtypes,
        }
    if isinstance(value, pd.Series):
        return {
            'type': 'series',
            'data': encode_value(value.tolist()),
            'index': encode_value(value.index.tolist()),
            'index_names': encode_value(value.index.names),
            'name': encode_value(value.name),
            'dtype': str(value.dtype),
        }
    if isinstance(value, (datetime, date)):
        return {'type': 'date', 'value': value.isoformat()}
    if isinstance(value, timedelta):
        return {
            'type': 'timedelta',
            'days': value.days,
            'seconds': value.seconds,
            'microseconds': value.microseconds,
        }
    if isinstance(value, tuple):
        return {'type': 'tuple', 'items': [encode_value(item) for item in value]}
    if isinstance(value, list):
        return {'type': 'list', 'items': [encode_value(item) for item in value]}
    if isinstance(value, dict):
        return {
            'type': 'dict',
            'items': [[encode_value(key), encode_value(item)] for key, item in value.items()],
        }
    if hasattr(value, 'item'):
        try:
            return encode_value(value.item())
        except (ValueError, TypeError):
            pass
    if value is None or isinstance(value, (bool, int, float, str)):
        return {'type': 'scalar', 'value': value}
    raise SaveFormatError(f'Unsupported save value type: {type(value).__name__}')


def decode_value(value):
    if not isinstance(value, dict) or 'type' not in value:
        raise SaveFormatError('Malformed value in save file')

    value_type = value['type']
    if value_type == 'scalar':
        return value.get('value')
    if value_type == 'date':
        text = value.get('value')
        if not isinstance(text, str):
            raise SaveFormatError('Malformed date in save file')
        parsed = datetime.fromisoformat(text)
        return parsed if 'T' in text else parsed.date()
    if value_type == 'timedelta':
        try:
            return timedelta(
                days=value['days'],
                seconds=value['seconds'],
                microseconds=value['microseconds'],
            )
        except (KeyError, TypeError) as exc:
            raise SaveFormatError('Malformed timedelta in save file') from exc
    if value_type == 'tuple':
        return tuple(decode_value(item) for item in value.get('items', []))
    if value_type == 'list':
        return [decode_value(item) for item in value.get('items', [])]
    if value_type == 'dict':
        output = {}
        for pair in value.get('items', []):
            if not isinstance(pair, list) or len(pair) != 2:
                raise SaveFormatError('Malformed dictionary in save file')
            key = decode_value(pair[0])
            output[key] = decode_value(pair[1])
        return output
    if value_type == 'series':
        data = decode_value(value['data'])
        index = decode_value(value['index'])
        index_names = decode_value(value['index_names'])
        series = pd.Series(data, index=index, name=decode_value(value.get('name')))
        if len(index_names) == 1:
            series.index.name = index_names[0]
        else:
            series.index.names = index_names
        try:
            series = series.astype(value['dtype'])
        except (KeyError, TypeError, ValueError):
            pass
        return series
    if value_type == 'dataframe':
        data = value.get('data')
        index = decode_value(value['index'])
        columns = decode_value(value['columns'])
        index_names = decode_value(value['index_names'])
        columns_names = decode_value(value['columns_names'])
        frame = pd.DataFrame(data, index=index, columns=columns)
        frame.index.names = index_names
        frame.columns.names = columns_names
        dtypes = value.get('dtypes', {})
        for column, dtype in dtypes.items():
            if column in frame.columns:
                try:
                    frame[column] = frame[column].astype(dtype)
                except (TypeError, ValueError):
                    pass
        return frame

    raise SaveFormatError(f'Unsupported value type in save file: {value_type}')


def encode_save(saved, defaults):
    if not isinstance(saved, dict) or not isinstance(defaults, dict):
        raise SaveFormatError('Saved inputs and defaults must be dictionaries')
    if not all(isinstance(key, str) for key in saved):
        raise SaveFormatError('Saved input names must be strings')
    if not all(isinstance(key, str) for key in defaults):
        raise SaveFormatError('Default input names must be strings')

    return {
        'format': FORMAT_NAME,
        'format_version': FORMAT_VERSION,
        'saved': encode_value(saved),
        'defaults': encode_value(defaults),
    }


def decode_save(payload):
    if not isinstance(payload, dict):
        raise SaveFormatError('Save file must contain a JSON object')
    if payload.get('format') != FORMAT_NAME:
        raise SaveFormatError('File is not an AT-CBA save')
    if payload.get('format_version') != FORMAT_VERSION:
        raise SaveFormatError(
            f'Unsupported save format version: {payload.get("format_version")}'
        )
    if 'saved' not in payload or 'defaults' not in payload:
        raise SaveFormatError('Save file is missing saved inputs or defaults')

    saved = decode_value(payload['saved'])
    defaults = decode_value(payload['defaults'])
    if not isinstance(saved, dict) or not isinstance(defaults, dict):
        raise SaveFormatError('Saved inputs and defaults must be dictionaries')
    return {'saved': saved, 'defaults': defaults}


class Inputs(dict):
    '''
    Dict-like container for inputs from streamlit widgets.
    Stores saved values in st.session_state, to allow saving 
    and loading of all widget states.
    Stores default values in st.session_state to allow user
    to reset widgets to defaults, even between saved and loaded
    sessions.

    The first time an Inputs object is created, defaults and
    saved values are stored in st.session_state.

    On subsequent re-runs, creating the object re-links it
    to the values stored in st.session_state.

    To create a completely new Inputs object,
    del(st.session_state['_streamlit_saves']) or 
    st.session_state.clear()

    '''
    def __init__(
            self,
            defaults:dict|None = None,
            saved:dict|None = None

    ):
        super().__init__()

        if "_streamlit_saves" not in st.session_state:
            st.session_state["_streamlit_saves"] = {}
            self.session_state = st.session_state["_streamlit_saves"]
            self.session_state["defaults"] = copy.deepcopy(defaults)

            if saved is None:
                self.session_state["saved"] = copy.deepcopy(defaults)
            else:
                for item in defaults:
                    if item not in saved:
                        saved[item] = defaults[item]
                self.session_state["saved"] = copy.deepcopy(saved)
            
            self.session_state["keys"] = dict(zip(self.session_state["saved"],self.session_state["saved"]))
        else:
            self.session_state = st.session_state["_streamlit_saves"]
        
        self.invalid_inputs = []


    def reset_to_default(self,name):
        self.session_state["saved"][name] = copy.deepcopy(self.session_state["defaults"][name])
        self.session_state["keys"][name] = self.session_state["keys"][name] + "_"
        st.rerun()

    def widget(
            self,
            widget,
            name:str,
            reset_button:bool|None = None,
            **kwargs
            ):
        '''
        Wrapper for streamlit widgets. Allows Inputs object
        to capture their state and provides them with default
        values.

        Example usage:
        #Display an input widget to the user
        inputs.widget(
            widget = st.data_editor,
            name: 'user_table',
            )
        
        #Use the input data for calculations
        spam = inputs['user_table']*100
        '''
        if reset_button is None and widget is st.data_editor:
            reset_button = True
        else:
            reset_button = False
        
        if widget is st.data_editor:
            kwargs["data"] = self.session_state["saved"][name]
        elif widget is st.selectbox:
            #Find the index of the listed default
            kwargs["index"] = kwargs["options"].index(self.session_state["saved"][name])
            kwargs["label"] = name
        else:
            kwargs["value"] = self.session_state["saved"][name]
            kwargs["label"] = name
        
        
        self[name] = widget(
            key = self.session_state["keys"][name],
            **kwargs
            )
        if reset_button:
            if st.button("Reset to default",key=name+"_reset"):
                self.reset_to_default(name)
    
    def set_from_saved(
            self,
            name:str,
    ):
        self[name] = self.session_state["saved"][name]
    
    def to_json_bytes(self):
        saved = {k:v for k,v in self.items()}
        defaults = self.session_state['defaults']
        output = encode_save(saved, defaults)
        return json.dumps(output, ensure_ascii=False, allow_nan=False).encode('utf-8')

    def download_button(self,label,file_name,**kwargs):
        filename_error = validate_windows_filename(file_name)
        if filename_error:
            st.error(f'Cannot download file: {filename_error}')
            return

        st.download_button(
            label = label,
            data = self.to_json_bytes(),
            file_name = file_name,
            mime = 'application/json',
            **kwargs
        )

    def copy(self):
        '''
        Return a copy of all current inputs without associated
        defaults
        '''
        output = {}
        for key in self.keys():
            output[key] = copy.deepcopy(self[key])
        return output


def load_save(uploaded):
    try:
        uploaded.seek(0)
        payload = json.loads(uploaded.read().decode('utf-8'))
        data = decode_save(payload)
    except Exception as e:
        st.error(f'Failed to decode: {e}')
        return None

    project_name = data['saved'].get('Project name')
    filename_error = validate_windows_filename(project_name)
    if filename_error:
        st.error(f'Invalid project name in save file: {filename_error}')
        return None

    try:
        save = Inputs(
            defaults = data['defaults'],
            saved = data['saved']
        )
    except Exception as e:
        st.error(f'Save file invalid: {e}')
        return None

    return save


INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1F]')
RESERVED_WINDOWS_NAMES = {
    'CON', 'PRN', 'AUX', 'NUL',
    *(f'{prefix}{number}' for prefix in ('COM', 'LPT') for number in range(1, 10)),
}


def validate_windows_filename(filename: str) -> str | None:
    '''
    Validate a filename intended for Windows.

    Returns an error message if invalid, otherwise None.
    '''
    if not isinstance(filename, str):
        return 'Filename must be text'

    filename = unicodedata.normalize('NFC', filename)

    if not filename.strip():
        return 'Project name cannot be blank'

    if len(filename) > 255:
        return 'Filename must be 255 characters or fewer'

    if INVALID_FILENAME_CHARS.search(filename):
        return 'Filename cannot contain < > : " / \\ | ? * or control characters'

    if filename.endswith((' ', '.')):
        return 'Filename cannot end with a space or full stop'

    if PureWindowsPath(filename).name != filename:
        return 'Filename cannot contain a directory path'

    stem = filename.split('.', 1)[0].upper()
    if stem in RESERVED_WINDOWS_NAMES:
        return f'Filename uses reserved Windows name "{stem}"'

    return None