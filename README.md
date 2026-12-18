# Стоит ли повторить тему?

Студент вводит баллы за тест и практическую работу. Сервис советует повторить тему (1) или двигаться дальше (0). Вариант В, логистическая регрессия на CPU. Данные придуманы для проекта. На маленьком наборе точность выросла с 9/14 до 13/14. [Правила разметки](eval.md) и [паспорт](project_passport.md).

## Запуск

Нужны Git и Python 3.12. Для контейнера нужен Docker, для Airflow — Linux. Команды для Bash из корня клона. Данные уже в Git. Веса создаются локально.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export GIT_COMMIT=$(git rev-parse HEAD)
export MODEL_VERSION=v2
python model.py v2
python pipeline.py
python -m pytest -q
python -m uvicorn app:app --no-access-log
```

В PowerShell после установки Python 3.12 можно обойтись без активации.

```powershell
py -3.12 -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
$env:GIT_COMMIT = git rev-parse HEAD
$env:MODEL_VERSION = "v2"
.venv/Scripts/python pipeline.py
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m uvicorn app:app --no-access-log
```

В другом терминале проверьте API (в Windows используйте curl.exe).

```bash
curl localhost:8000/health
curl localhost:8000/version
curl localhost:8000/predict -H 'Content-Type: application/json' -d '{"quiz":8,"lab":0}'
```

Ожидаются status=ok, версия v2 и JSON с repeat=1, version=v2 и уникальным request_id. Оба балла обязательны, целые от 0 до 10. Иначе ответ 422 до вызова модели. Журнал JSON идёт в терминал. Ctrl+C останавливает сервер.

## Сравнение и выпуск

В активном окружении с заданным GIT_COMMIT выполните по отдельности.

```bash
MODEL_VERSION=v1 python pipeline.py
MODEL_VERSION=v2 python pipeline.py
mlflow ui --backend-store-uri ./mlruns
```

Для v1 ожидается код выхода 1. В http://127.0.0.1:5000 откройте experiment practice, сравните accuracy и report.csv. В Models появится только прошедшая проверку модель. Каждый запуск получает свой ID.

Шаги вызываются также по одному, например `python pipeline.py prepare`. prepare записывает хеши, evaluate обучает модель по train.csv, проверяет по eval.csv и сохраняет модель и отчёт в work/<версия>. validate отмечает допуск в run.json. publish регистрирует модель и заменяет файл для API. Запускайте шаги последовательно в одном каталоге. При отсутствии v2.joblib сначала выполните полный pipeline. Если не задан GIT_COMMIT, повторите export из инструкции.

## Airflow

В том же Bash после установки проекта создайте отдельное окружение для Airflow.

```bash
python3.12 -m venv .air
.air/bin/pip install apache-airflow==2.10.5 --constraint https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-3.12.txt
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags"
.air/bin/airflow db migrate
MODEL_VERSION=v1 .air/bin/python dags/practice.py
MODEL_VERSION=v2 .air/bin/python dags/practice.py
MODEL_VERSION=v2 .air/bin/python dags/practice.py
```

Встроенный dag.test() запускает задачи без планировщика. Для v1 проверяется отказ validate, для двух следующих запусков — успех publish. Итоги задач печатаются в конце. [GitHub Actions](https://github.com/lolchan3670/mds-2026-golubtsov-ML-proj/actions/workflows/ci.yml) запускает эти же проверки после push или вручную через Run workflow. Смотрите шаги Block v1, Publish v2 и Repeat v2.

## Docker и откат

После публикации v2 освободите порт 8000 и выполните команды ниже. Если Docker Desktop недоступен, проверьте docker version и состояние Linux engine.

```bash
docker build -t practice:v2 .
docker run -d --name practice -p 127.0.0.1:8000:8000 --cpus=1 --memory=1g practice:v2
docker logs practice
```

Повторите три запроса выше. Перед обновлением сохраните образ командой `docker tag practice:v2 practice:previous`. Для отката остановите и удалите только контейнер сервиса командой `docker rm -f practice`, повторите docker run с practice:previous и проверьте API. Локально перед повторным выпуском сохраните `cp v2.joblib previous.joblib`. Для восстановления выполните `cp previous.joblib v2.joblib`, перезапустите Uvicorn и повторите тесты. Используйте только свои файлы joblib.
