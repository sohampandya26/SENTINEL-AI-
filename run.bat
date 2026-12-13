@echo off
if not exist .venv python -m venv .venv
call .venv\Scripts\activate
pip install -q -r requirements.txt
if not exist model.joblib python train.py
if "%SECRET_KEY%"=="" set SECRET_KEY=%RANDOM%%RANDOM%%RANDOM%%RANDOM%-change-me
python app.py
