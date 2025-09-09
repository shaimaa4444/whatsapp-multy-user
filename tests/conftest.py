"""إعدادات pytest المشتركة"""

import pytest
import os

# تعيين متغيرات البيئة للاختبار
os.environ['TESTING'] = 'true'
os.environ['DEBUG'] = 'false'
os.environ['LOG_LEVEL'] = 'ERROR'
os.environ['DATABASE_URL'] = 'sqlite:///./test.db'


@pytest.fixture
def test_data():
    """بيانات اختبار أساسية"""
    return {
        "name": "Test",
        "value": 42,
        "items": [1, 2, 3, 4, 5]
    }