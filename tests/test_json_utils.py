import pytest

from mingli_customer.json_utils import extract_json_object


def test_pure_json_parses():
    text = '{"a": 1, "b": 2}'
    assert extract_json_object(text) == {"a": 1, "b": 2}


def test_json_surrounded_by_text_parses():
    text = 'prefix\n{"a": 1, "b": {"c": 2}}\nsuffix'
    assert extract_json_object(text) == {"a": 1, "b": {"c": 2}}


def test_malformed_json_raises_value_error():
    text = 'prefix {"a": 1, } suffix'
    with pytest.raises(ValueError):
        extract_json_object(text)


def test_non_dict_json_raises_value_error():
    text = '[1, 2, 3]'
    with pytest.raises(ValueError):
        extract_json_object(text)


def test_greedy_nested_json_case_works():
    text = 'x {"outer": {"inner": {"k": "v"}}, "n": 1} y {"later": true}'
    assert extract_json_object(text) == {"outer": {"inner": {"k": "v"}}, "n": 1}
