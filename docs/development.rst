Разработка и тестирование
============================

Установка
---------

Требуется Python 3.10+.

.. code-block:: console

   python -m venv .venv
   python -m pip install -r requirements.txt
   python main.py

Тестирование
------------

.. code-block:: console

   python -m unittest discover -s tests -v

HTML-документация
-----------------

.. code-block:: console

   python -m pip install -r requirements-dev.txt
   sphinx-build -b html docs docs/_build/html

Особенности
-----------

* Функции и игровые классы разнесены по отдельным модулям.
* Скорость шляп, интервал их появления и число жизней хранятся в settings.py.
* Игровые параметры и веса появления находятся в game_config.ini.
* Игра рисуется в виртуальных координатах 800x600.
