# Домашнее задание 6. Статический анализ и CI

Учебный Python-клиент для работы с аккаунтами. Для запуска нужны Python 3.12 и JDK 17. Системные тесты автоматически поднимают сервер из `server/HomeTask04Java.jar` на свободном порту и используют временную базу.

Команды для активированного виртуального окружения.

```sh
python -m pip install -r requirements-ci.txt
python scripts/checks.py
```

Скрипт последовательно запускает Black, Flake8, проверку когнитивной сложности, Pyrefly, Vulture, Bandit и pytest. Он сохраняет консольный вывод в `static-analysis-report.md` и возвращает код первой проваленной проверки. GitHub Actions публикует этот файл в сводке успешного запуска и в artifact `static-analysis-report`.

- [Аналитическая часть отчёта](REPORT.md)
- [Фактические результаты локального запуска](reports/after-local.md)
