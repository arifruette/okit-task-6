# Статический анализ и тесты

Python 3.12.13 · win32

## 1. Black

`black --check --diff .` · код возврата **0**

````text
All done! ✨ 🍰 ✨
18 files would be left unchanged.
````

## 2. Flake8

`flake8 --extend-ignore=CCR001 src` · код возврата **0**

Консольный вывод пуст.

## 3. Когнитивная сложность

`flake8 --select=CCR001 --max-cognitive-complexity=7 src` · код возврата **0**

Консольный вывод пуст.

## 4. Pyrefly

`pyrefly check --config pyrefly.toml` · код возврата **0**

````text
 INFO Checking project configured at `<workspace>\submission-project\pyrefly.toml`
 INFO 0 errors
````

## 5. Vulture

`vulture src vulture_whitelist.py` · код возврата **0**

Консольный вывод пуст.

## 6. Bandit

`bandit -r src` · код возврата **0**

````text
[main]	INFO	profile include tests: None
[main]	INFO	profile exclude tests: None
[main]	INFO	cli include tests: None
[main]	INFO	cli exclude tests: None
[main]	INFO	running on Python 3.12.13
Run started:2026-12-10 19:35:20.181498+00:00

Test results:
	No issues identified.

Code scanned:
	Total lines of code: 552
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 3

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
Files skipped (0):
````

## 7. pytest

`pytest -ra` · код возврата **0**

````text
============================= test session starts =============================
platform win32 -- Python 3.12.13, pytest-8.1.1, pluggy-1.7.0
rootdir: <workspace>\submission-project
configfile: pytest.ini
testpaths: tests
plugins: platformdirs-4.14.10
collected 72 items

tests\ru\hse\client\TestServerClientSystem.py ...                        [  4%]
tests\ru\hse\client\TestServerlessAccountManagerAuth.py ..............   [ 23%]
tests\ru\hse\client\TestServerlessAccountModuleData.py ................. [ 47%]
                                                                         [ 47%]
tests\ru\hse\client\TestServerlessClientIntegrationAuth.py ............  [ 63%]
tests\ru\hse\client\TestServerlessClientIntegrationData.py ............. [ 81%]
.............                                                            [100%]

============================= 72 passed in 7.40s ==============================
````

