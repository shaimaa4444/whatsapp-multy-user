"""اختبارات بسيطة للتأكد من عمل pytest"""

import pytest
import os

def test_environment():
    """اختبار متغيرات البيئة"""
    assert os.getenv('TESTING', 'false').lower() == 'true'

def test_basic_math():
    """اختبار رياضي بسيط"""
    assert 2 + 2 == 4
    assert 10 * 5 == 50

def test_string_operations():
    """اختبار عمليات النصوص"""
    text = "Hello World"
    assert text.lower() == "hello world"
    assert len(text) == 11

@pytest.mark.unit
def test_list_operations():
    """اختبار عمليات القوائم"""
    my_list = [1, 2, 3, 4, 5]
    assert len(my_list) == 5
    assert sum(my_list) == 15
    assert max(my_list) == 5

@pytest.mark.unit
def test_dict_operations():
    """اختبار عمليات القواميس"""
    my_dict = {'name': 'Test', 'age': 25}
    assert my_dict['name'] == 'Test'
    assert 'age' in my_dict
    assert len(my_dict) == 2

class TestBasicClass:
    """فئة اختبارات أساسية"""
    
    def test_class_method(self):
        """اختبار طريقة الفئة"""
        assert True
    
    def test_setup_method(self):
        """اختبار إعداد الطريقة"""
        self.test_value = 42
        assert self.test_value == 42