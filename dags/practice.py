from datetime import datetime
from pathlib import Path
import os

from airflow import DAG
from airflow.operators.bash import BashOperator

root = Path(__file__).resolve().parents[1]

with DAG("practice", start_date=datetime(2026, 1, 1), schedule=None,
         catchup=False, max_active_runs=1) as dag:
    tasks = []
    for step in ["prepare", "evaluate", "validate", "publish"]:
        tasks.append(BashOperator(task_id=step, cwd=str(root),
                                  bash_command=f'.venv/bin/python pipeline.py {step}'))
    tasks[0] >> tasks[1] >> tasks[2] >> tasks[3]

if __name__ == "__main__":
    run = dag.test()
    states = {task.task_id: task.state for task in run.get_task_instances()}
    print(states)
    assert states["evaluate"] == "success"
    if os.getenv("MODEL_VERSION") == "v1":
        assert states["validate"] == "failed" and states["publish"] != "success"
    else:
        assert states["publish"] == "success"
